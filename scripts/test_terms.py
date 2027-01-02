import unittest
from terms import review

class Education(unittest.TestCase):
    def test_jan1(self):
        row=dict(title="HEC Opens USAT and HAT Tests Registration for Stipendium Hungaricum Scholarship")
        review(row)
        self.assertEqual(row['title_zh'].count('奖学金'),1)

    def test_jan2(self):
        row=dict(title='AIOU Opens Spring 2027 Admissions From Matric to PhD',title_zh='从硕士到博士')
        review(row)
        self.assertIn('中学',row['title_zh'])
        row=dict(summary='List of institutions licensed to sponsor migrant students under the Student and Child Student routes.',summary_zh='资助移民学生')
        review(row)
        self.assertIn('签证担保',row['summary_zh'])
        row=dict(summary='Scholarships sponsor migrant students',summary_zh='奖学金资助移民学生')
        review(row)
        self.assertIn('资助',row['summary_zh'])
