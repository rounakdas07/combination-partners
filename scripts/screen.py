"""Deterministic screening. No model, manually chosen rows or invented fields."""
import collections
import csv
import datetime as dt
import hashlib
import gzip
import json
from pathlib import Path
import random
import re

ROOT = Path(__file__).resolve().parents[1]
AS_OF = dt.date(2026, 11, 28)
RECENT = AS_OF - dt.timedelta(days=180)
FRESH = AS_OF - dt.timedelta(days=365)
OPEN = {'RECRUITING', 'NOT_YET_RECRUITING'}
NETWORK = re.compile(r'astrazeneca|medimmune|exscientia|phoremost|dalton\s*tx|deep science ventures|big picture bio', re.I)
ONCOLOGY = re.compile(r'cancer|carcinoma|tumou?r|neoplasm|malignan|lymphoma|leuk(?:a)?emia|myeloma|sarcoma|glioma|glioblastoma|melanoma|myelodysplas|mesothelioma|blastoma|myelofibrosis|chordoma', re.I)
EXCLUDE_DRUG = re.compile(r'placebo|saline|sodium chloride|contrast agent|radiotracer|\bPET\b|\bMRI\b|\bposaconazole\b|\bSoC\b|standard of care|standard .*therapy|supportive care|^chemo(?:therapy)?$|investigator.?s choice|rescue medication|h2 receptor|^azoles$|^oral treatment|^anti.pd.1$', re.I)
INTERACTION_ARM = re.compile(r'\bDDI\b|drug(?:[- ]| to )drug interaction|gastric pH|CYP[0-9]|pharmacokinetic (?:interaction|substudy)|food.effect', re.I)
OPTIMISE = re.compile(r'dose[ -](?:escalat\w*|optimi\w*|finding|schedule)|dosing regimen|recommended (?:phase\s*(?:2|ii)|dose)|maximum tolerated dose|dosing sequence|sequen(?:ce|cing) of (?:the )?(?:drugs|treatment)', re.I)
CSV_FIELDS = ['rank', 'sponsor', 'nct_id', 'title', 'conditions', 'phases', 'status', 'first_posted', 'updated', 'start', 'start_type', 'primary_completion', 'primary_completion_type', 'recently_registered', 'optimisation_signal', 'optimisation_excerpt', 'combination_arms', 'uk_sites', 'source_url', 'next_step']

def norm(value):
    return re.sub(r'\s+', ' ', str(value or '')).strip()

def day(value):
    # A month-only or year-only date is deliberately not treated as an exact day.
    try:
        return dt.date.fromisoformat(value) if len(value) == 10 else None
    except (ValueError, TypeError):
        return None

def sponsor_key(value):
    return re.sub(r'[^a-z0-9]', '', norm(value).lower())

def same_arm_combinations(module):
    drugs = [x for x in module.get('interventions', []) if x.get('type') in {'DRUG', 'BIOLOGICAL'} and not EXCLUDE_DRUG.search(x.get('name', ''))]
    result = []
    for arm in module.get('armGroups', []):
        if arm.get('type') != 'EXPERIMENTAL':
            continue
        label = norm(arm.get('label'))
        if INTERACTION_ARM.search(label + ' ' + norm(arm.get('description'))):
            continue
        if re.search(r'monotherapy|food effect|drug.drug interaction', label, re.I) and not re.search(r'combination', label, re.I):
            continue
        refs = {norm(x).casefold() for x in arm.get('interventionNames', [])}
        matches = []
        for drug in drugs:
            name = norm(drug.get('name'))
            ref = f'{drug["type"].title()}: {name}'.casefold()
            linked = label in [norm(x) for x in drug.get('armGroupLabels', [])] or ref in refs
            if name and linked:
                matches.append(name)
        matches = list(dict.fromkeys(matches))
        if len(matches) >= 2:
            description = norm(arm.get('description'))
            result.append({'label': label, 'drugs': matches, 'description': description[:360], 'alternatives_flag': bool(re.search(r'and/or|with or without|histology|investigator.?s choice', label + ' ' + description, re.I))})
    return result

def optimisation_evidence(p):
    fields = [('briefTitle', p.get('identificationModule', {}).get('briefTitle', ''))]
    fields += [(f'primaryOutcomes[{i}].measure', x.get('measure', '')) for i, x in enumerate(p.get('outcomesModule', {}).get('primaryOutcomes', []))]
    matched_labels = {a['label'] for a in same_arm_combinations(p.get('armsInterventionsModule', {}))}
    fields += [(f'armGroups[{i}].label', x.get('label', '')) for i, x in enumerate(p.get('armsInterventionsModule', {}).get('armGroups', [])) if norm(x.get('label')) in matched_labels]
    fields += [(f'armGroups[{i}].description', x.get('description', '')) for i, x in enumerate(p.get('armsInterventionsModule', {}).get('armGroups', [])) if norm(x.get('label')) in matched_labels]
    for field, text in fields:
        text = norm(text)
        match = OPTIMISE.search(text)
        if match:
            return {'field': field, 'term': match.group(), 'excerpt': text[max(0, match.start() - 55):match.end() + 125]}
    return None

def screen(study):
    p = study.get('protocolSection', {})
    ident = p.get('identificationModule', {})
    nct = ident.get('nctId', '')
    sponsor = p.get('sponsorCollaboratorsModule', {}).get('leadSponsor', {})
    status = p.get('statusModule', {})
    design = p.get('designModule', {})
    conditions = p.get('conditionsModule', {}).get('conditions', [])
    if not re.fullmatch(r'NCT\d{8}', nct) or not norm(sponsor.get('name')):
        return None, 'missing_identifier_or_sponsor'
    if sponsor.get('class') != 'INDUSTRY' or design.get('studyType') != 'INTERVENTIONAL':
        return None, 'not_industry_interventional'
    if design.get('designInfo', {}).get('primaryPurpose') != 'TREATMENT' or not ONCOLOGY.search(' '.join(conditions)) or p.get('eligibilityModule', {}).get('healthyVolunteers') is True:
        return None, 'not_cancer_treatment_population'
    if status.get('overallStatus') not in OPEN:
        return None, 'not_recruiting_or_pending'
    if not set(design.get('phases', [])).intersection({'PHASE1', 'PHASE2'}) or 'PHASE3' in design.get('phases', []):
        return None, 'not_phase_1_or_2_only'
    update = status.get('lastUpdatePostDateStruct', {}).get('date', '')
    first = status.get('studyFirstPostDateStruct', {}).get('date', '')
    if not day(update) or not FRESH <= day(update) <= AS_OF or not day(first) or day(first) > AS_OF:
        return None, 'old_missing_or_future_record_date'
    locations = p.get('contactsLocationsModule', {}).get('locations', [])
    uk = [{'facility': norm(x.get('facility')) or 'Facility not named', 'city': norm(x.get('city')) or 'City not listed', 'status': x.get('status', 'UNKNOWN')} for x in locations if x.get('country') == 'United Kingdom' and x.get('status') in OPEN]
    if not uk:
        return None, 'no_open_uk_site_listed'
    # Remove duplicate site entries without estimating missing information.
    uk = list({(x['facility'].casefold(), x['city'].casefold(), x['status']): x for x in uk}.values())
    collaborators = [x.get('name', '') for x in p.get('sponsorCollaboratorsModule', {}).get('collaborators', [])]
    if NETWORK.search(' '.join([sponsor['name']] + collaborators)):
        return None, 'disclosed_network_in_sponsor_or_collaborator'
    arms = same_arm_combinations(p.get('armsInterventionsModule', {}))
    if not arms:
        return None, 'no_experimental_arm_with_two_named_drugs'
    evidence = optimisation_evidence(p)
    start = status.get('startDateStruct', {})
    completion = status.get('primaryCompletionDateStruct', {})
    row = {'nct_id': nct, 'sponsor': norm(sponsor['name']), 'title': norm(ident.get('briefTitle')), 'conditions': conditions, 'phases': design.get('phases', []), 'status': status['overallStatus'], 'first_posted': first, 'updated': update, 'start': start.get('date', ''), 'start_type': start.get('type', ''), 'primary_completion': completion.get('date', ''), 'primary_completion_type': completion.get('type', ''), 'recently_registered': day(first) >= RECENT, 'optimisation_signal': bool(evidence), 'optimisation_evidence': evidence, 'combination_arms': arms, 'uk_sites': uk, 'collaborators': collaborators, 'source_url': f'https://clinicaltrials.gov/study/{nct}', 'api_url': f'https://clinicaltrials.gov/api/v2/studies/{nct}', 'next_step': 'Check the sponsor’s current partnerships route and ask whether an independent combination-model review would support this programme.'}
    return row, 'kept'

def rank_key(r):
    return (-int(r['recently_registered']), -int(r['optimisation_signal']), -day(r['first_posted']).toordinal(), -day(r['updated']).toordinal(), r['nct_id'])

def csv_row(r):
    x = {key: r.get(key, '') for key in CSV_FIELDS}
    x['conditions'] = '; '.join(r['conditions'])
    x['phases'] = '; '.join(r['phases'])
    x['optimisation_excerpt'] = (r['optimisation_evidence'] or {}).get('excerpt', '')
    x['combination_arms'] = '\n'.join(f'{a["label"]}: ' + ' + '.join(a['drugs']) for a in r['combination_arms'])
    x['uk_sites'] = '\n'.join(f'{s["facility"]}, {s["city"]} ({s["status"]})' for s in r['uk_sites'])
    return {k: ("'" + v if isinstance(v, str) and v.lstrip().startswith(('=', '+', '-', '@')) else v) for k, v in x.items()}

def main():
    raw = json.loads((ROOT / '.cache/studies.json').read_text())
    retrieval = json.loads((ROOT / 'data/retrieval.json').read_text())
    counts, audit, kept, seen = collections.Counter(), [], [], set()
    for study in raw:
        nct = study.get('protocolSection', {}).get('identificationModule', {}).get('nctId', '')
        if nct in seen:
            counts['duplicate_nct_id'] += 1
            audit.append({'nct_id': nct, 'decision': 'duplicate_nct_id'})
            continue
        seen.add(nct)
        row, reason = screen(study)
        counts[reason] += 1
        audit.append({'nct_id': nct, 'decision': reason, 'source_url': f'https://clinicaltrials.gov/study/{nct}'})
        if row:
            kept.append(row)
    kept.sort(key=rank_key)
    sponsors = {}
    for row in kept:
        key = sponsor_key(row['sponsor'])
        if key not in sponsors:
            sponsors[key] = {'id': key, 'name': row['sponsor'], 'lead_id': row['nct_id'], 'trial_ids': [], 'rank': len(sponsors) + 1}
        sponsors[key]['trial_ids'].append(row['nct_id'])
        row['rank'] = sponsors[key]['rank']
    metadata = {'as_of': AS_OF.isoformat(), 'recent_cutoff': RECENT.isoformat(), 'fresh_cutoff': FRESH.isoformat(), 'pulled': len(raw), 'kept': len(kept), 'dropped': len(raw) - len(kept), 'sponsors': len(sponsors), 'recent_sponsors': sum(next(r for r in kept if r['nct_id'] == x['lead_id'])['recently_registered'] for x in sponsors.values()), 'decision_counts': dict(counts), 'ranking': 'Recent first posting (last 180 days), then a dose/sequence signal in the title, primary outcomes or arm label/description, then newest first posting and update. One leading trial per sponsor. UK site presence is a filter, not proof of a UK headquarters.', 'source_query': 'https://clinicaltrials.gov/search?cond=cancer&aggFilters=phase:1%202,status:act%20rec%20not,spons:industry', 'retrieval': retrieval}
    contact_file = ROOT / 'data/contact-routes.json'
    contacts = json.loads(contact_file.read_text()) if contact_file.exists() else {}
    output = {'meta': metadata, 'sponsors': list(sponsors.values()), 'trials': kept, 'contact_routes': contacts}
    (ROOT / 'data/brief.json').write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n')
    with (ROOT / 'data/cleaned-trials.csv').open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS); w.writeheader(); w.writerows(map(csv_row, kept))
    with (ROOT / 'data/screening-audit.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['nct_id', 'decision', 'source_url']); w.writeheader(); w.writerows(audit)
    retained_records = [json.loads(json.dumps(s)) for s in raw if s['protocolSection']['identificationModule']['nctId'] in {r['nct_id'] for r in kept}]
    for record in retained_records:
        locations = record['protocolSection'].get('contactsLocationsModule', {})
        locations.pop('centralContacts', None)
        locations.pop('overallOfficials', None)
        for site in locations.get('locations', []):
            site.pop('contacts', None)
    retained_text = json.dumps(retained_records, ensure_ascii=False, indent=2) + '\n'
    (ROOT / 'data/retained-source-records.json.gz').write_bytes(gzip.compress(retained_text.encode(), mtime=0))
    sample = random.Random(20261128).sample(kept, min(10, len(kept)))
    report = ['# Quality report', '', f'As of {AS_OF}. Complete query: {retrieval["complete"]}.', '', f'Pulled **{len(raw):,}**; kept **{len(kept):,}** trials across **{len(sponsors):,}** sponsor name groups; dropped **{len(raw)-len(kept):,}**.', '', 'Each record receives its first failing rule. Counts therefore reconcile without double-counting.', '', '| Decision | Count |', '|---|---:|']
    report += [f'| {k} | {v:,} |' for k, v in counts.items()]
    report += ['', '## Ten reproducible random retained rows', '', 'Seed: 20261128. These rows do not set the ranking.', '', '| Registry record | Sponsor | First posted | Open UK sites |', '|---|---|---|---:|']
    report += [f'| [{r["nct_id"]}]({r["source_url"]}) | {r["sponsor"]} | {r["first_posted"]} | {len(r["uk_sites"])} |' for r in sample]
    report += ['', '## Missing data and scope', '', f'Missing titles: {sum(not r["title"] for r in kept)}. Missing exact first-posted dates among retained rows: 0. Unknown start dates: {sum(not r["start"] for r in kept)}. Sponsors without a recent first posting: {sum(not next(r for r in kept if r["nct_id"]==s["lead_id"])["recently_registered"] for s in sponsors.values())}.', '', 'Missing fields stay blank or explicitly unknown; no imputation. Sponsor punctuation and case are normalised; subsidiaries are not consolidated without evidence. Trial counts must not be read as distinct assets, new programmes, buyers, or drug pairs.', '', 'The same-arm rule is a screen. Multiple drugs can represent sequence, conditioning, or alternatives within an arm. Check the protocol before outreach. No synergy, efficacy, dosing or treatment recommendation is made. Status is registry-reported. Private relationships and customer interest are unknown. Network exclusions cover only named sponsor/collaborator matches, not every drug licensor or personal connection.']
    (ROOT / 'QUALITY_REPORT.md').write_text('\n'.join(report) + '\n')
    print('\n'.join(report))

if __name__ == '__main__':
    main()
