import copy
import gzip
import csv
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from screen import AS_OF, csv_row, day, same_arm_combinations, screen, rank_key

SOURCE = {s['protocolSection']['identificationModule']['nctId']: s for s in json.loads(gzip.decompress((ROOT / 'data/retained-source-records.json.gz').read_bytes()))}
DATA = json.loads((ROOT / 'data/brief.json').read_text())

class ScreeningTests(unittest.TestCase):
    def test_known_two_schedule_trial(self):
        row, reason = screen(SOURCE['NCT07808151'])
        self.assertEqual(reason, 'kept')
        self.assertEqual(len(row['combination_arms']), 2)
        self.assertTrue(all(set(a['drugs']) == {'Pembrolizumab', 'Porustobart'} for a in row['combination_arms']))

    def test_separate_monotherapies_are_not_a_combination(self):
        module = {'interventions': [{'type':'DRUG','name':'A','armGroupLabels':['A only']},{'type':'DRUG','name':'B','armGroupLabels':['B only']}], 'armGroups':[{'label':'A only','type':'EXPERIMENTAL'},{'label':'B only','type':'EXPERIMENTAL'}]}
        self.assertEqual(same_arm_combinations(module), [])

    def test_placebo_cannot_create_combination(self):
        module = {'interventions':[{'type':'DRUG','name':'A','armGroupLabels':['C']},{'type':'DRUG','name':'Placebo','armGroupLabels':['C']}], 'armGroups':[{'label':'C','type':'EXPERIMENTAL'}]}
        self.assertEqual(same_arm_combinations(module), [])

    def test_antifungal_cannot_create_cancer_combination(self):
        module = {'interventions':[{'type':'DRUG','name':'AMX-883','armGroupLabels':['C']},{'type':'DRUG','name':'Posaconazole','armGroupLabels':['C']}], 'armGroups':[{'label':'C','type':'EXPERIMENTAL'}]}
        self.assertEqual(same_arm_combinations(module), [])

    def test_generic_standard_care_is_not_a_named_drug(self):
        module = {'interventions':[{'type':'DRUG','name':'A','armGroupLabels':['C']},{'type':'DRUG','name':'AML SoC','armGroupLabels':['C']}], 'armGroups':[{'label':'C','type':'EXPERIMENTAL'}]}
        self.assertEqual(same_arm_combinations(module), [])

    def test_duplicate_drug_entries_do_not_increase_count(self):
        module={'interventions':[{'type':'DRUG','name':'A','armGroupLabels':['C']}]*2,'armGroups':[{'label':'C','type':'EXPERIMENTAL'}]}
        self.assertEqual(same_arm_combinations(module), [])

    def test_closed_site_is_not_open_uk_signal(self):
        obj=copy.deepcopy(SOURCE['NCT07808151'])
        for loc in obj['protocolSection']['contactsLocationsModule']['locations']:loc['status']='COMPLETED'
        self.assertEqual(screen(obj)[1],'no_open_uk_site_listed')

    def test_future_record_is_excluded(self):
        obj=copy.deepcopy(SOURCE['NCT07808151']);obj['protocolSection']['statusModule']['lastUpdatePostDateStruct']['date']='2026-12-01'
        self.assertEqual(screen(obj)[1],'old_missing_or_future_record_date')

    def test_healthy_volunteers_are_excluded(self):
        obj=copy.deepcopy(SOURCE['NCT07808151']);obj['protocolSection'].setdefault('eligibilityModule',{})['healthyVolunteers']=True
        self.assertEqual(screen(obj)[1],'not_cancer_treatment_population')

    def test_network_collaborator_is_excluded(self):
        obj=copy.deepcopy(SOURCE['NCT07808151']);obj['protocolSection']['sponsorCollaboratorsModule']['collaborators']=[{'name':'AstraZeneca'}]
        self.assertEqual(screen(obj)[1],'disclosed_network_in_sponsor_or_collaborator')

    def test_month_only_date_is_not_fabricated(self):
        self.assertIsNone(day('2026-11'))

    def test_csv_formula_protection(self):
        r=copy.deepcopy(DATA['trials'][0]);r['title']='  =1+2'
        self.assertTrue(csv_row(r)['title'].startswith("'"))

    def test_complete_audit_reconciles(self):
        with (ROOT / 'data/screening-audit.csv').open() as source:
            rows=list(csv.DictReader(source))
        self.assertEqual(len(rows),DATA['meta']['pulled'])
        self.assertEqual(sum(r['decision']=='kept' for r in rows),len(DATA['trials']))
        self.assertEqual(sum(DATA['meta']['decision_counts'].values()),DATA['meta']['pulled'])
        self.assertEqual(len({r['nct_id'] for r in DATA['trials']}),len(DATA['trials']))

    def test_all_retained_records_reproduce_from_source(self):
        for stored in DATA['trials']:
            with self.subTest(nct=stored['nct_id']):
                actual, reason=screen(SOURCE[stored['nct_id']])
                self.assertEqual(reason,'kept')
                expected={k:v for k,v in stored.items() if k!='rank'}
                self.assertEqual(actual,expected)
                self.assertTrue(all(len(a['drugs'])>=2 for a in stored['combination_arms']))

    def test_sponsor_groups_cover_exactly_retained_records(self):
        all_ids=[nct for s in DATA['sponsors'] for nct in s['trial_ids']]
        self.assertEqual(sorted(all_ids),sorted(r['nct_id'] for r in DATA['trials']))
        by_id={r['nct_id']:r for r in DATA['trials']}
        for s in DATA['sponsors']:
            self.assertEqual(s['lead_id'],min((by_id[x] for x in s['trial_ids']),key=rank_key)['nct_id'])

    def test_recent_flag_uses_first_post_not_update(self):
        r=next(x for x in DATA['trials'] if x['first_posted']<'2025-01-01')
        self.assertFalse(r['recently_registered'])

    def test_ddi_arms_are_not_cancer_combination_opportunities(self):
        module={'interventions':[{'type':'DRUG','name':'Investigational agent','armGroupLabels':['Cohort G (DDI sub-study)']},{'type':'DRUG','name':'Midazolam','armGroupLabels':['Cohort G (DDI sub-study)']}], 'armGroups':[{'label':'Cohort G (DDI sub-study)','type':'EXPERIMENTAL'}]}
        self.assertEqual(same_arm_combinations(module), [])

    def test_estimated_dates_are_preserved(self):
        row, reason=screen(SOURCE['NCT07808151'])
        self.assertEqual(reason, 'kept')
        self.assertEqual(row['start_type'], 'ESTIMATED')
        self.assertEqual(row['primary_completion_type'], 'ESTIMATED')

if __name__ == '__main__':unittest.main()
