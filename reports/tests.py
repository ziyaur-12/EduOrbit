from attendance import tests


class Reports(tests.Roster):
    def test_summary(self):
        self.client.post('/attendance/mark/', self.data)
        self.assertContains(self.client.get('/reports/'), '1 present')
        self.assertContains(self.client.get('/reports/?export=csv'), 'A1,Dev,Math,1,0')
        self.assertContains(self.client.get('/reports/?export=csv&end=2025-01-01'), 'A1,Dev,Math,0,0')
        self.assertContains(self.client.get('/reports/?start=2026-01-01&end=2025-01-01'), 'Start date')
