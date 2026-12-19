from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User

from .models import Category, Event


class EventHubTests(APITestCase):
    def setUp(self):
        self.organizer = User.objects.create_user('Organizer@Example.com', 'Str0ng-pass!')
        self.other = User.objects.create_user('other@example.com', 'Str0ng-pass!')
        self.web = Category.objects.create(name='Web Dev', slug='web-dev')
        self.ai = Category.objects.create(name='AI', slug='ai')

    def make_event(self, **kwargs):
        data = {
            'title': 'Django Day', 'category': self.web, 'organizer': self.organizer, 'location': 'Yangon',
            'start_date': timezone.now() + timedelta(days=10), 'price': 100, 'max_capacity': 1,
        }
        return Event.objects.create(**{**data, **kwargs})

    def payload(self, **kwargs):
        data = {
            'title': 'New', 'category_id': self.web.id, 'location': 'Online',
            'start_date': timezone.now() + timedelta(days=5), 'price': '20.00', 'max_capacity': 50,
        }
        return {**data, **kwargs}

    # Accounts
    def test_register_and_login_with_email(self):
        data = {'email': 'New@Example.com', 'password': 'Str0ng-pass!'}
        response = self.client.post('/api/auth/register/', data)
        self.assertEqual(response.status_code, 201)
        self.assertNotIn('password', response.data)
        self.assertEqual(self.client.post('/api/auth/register/', data).status_code, 400)
        response = self.client.post('/api/auth/login/', {**data, 'email': 'NEW@example.com'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('token', response.data)
        response = self.client.post('/api/auth/login/', {**data, 'password': 'wrong'})
        self.assertEqual(response.status_code, 400)

    # Queries
    def test_active_events_take_one_query(self):
        for _ in range(5):
            self.make_event()
        with self.assertNumQueries(1):
            for event in Event.objects.active():
                str(event.category), str(event.organizer)

    def test_event_list_query_count_does_not_grow(self):
        for _ in range(5):
            self.make_event()
        with self.assertNumQueries(2):  # pagination count + events
            self.client.get('/api/events/')

    def test_cheap_or_web_dev(self):
        web = self.make_event(price=100)
        cheap = self.make_event(price='49.99', category=self.ai)
        self.make_event(price=50, category=self.ai)
        self.assertCountEqual(Event.objects.cheap_or_web_dev(), [web, cheap])

    def test_over_capacity(self):
        over, full = self.make_event(), self.make_event()
        over.attendees.add(self.organizer, self.other)
        full.attendees.add(self.other)
        self.assertCountEqual(Event.objects.over_capacity(), [over])

    # API
    def test_crud(self):
        self.client.force_authenticate(self.organizer)
        response = self.client.post('/api/events/', self.payload())
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['organizer']['email'], 'organizer@example.com')
        url = f"/api/events/{response.data['id']}/"
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.put(url, self.payload(title='Changed')).data['title'], 'Changed')
        self.assertEqual(self.client.patch(url, {'price': '5.00'}).data['price'], '5.00')
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_invalid_data(self):
        self.client.force_authenticate(self.organizer)
        for bad in ({'price': '-1'}, {'max_capacity': 0}, {'category_id': 999}, {'title': ''},
                    {'start_date': timezone.now() - timedelta(days=1)}):
            with self.subTest(bad):
                self.assertEqual(self.client.post('/api/events/', self.payload(**bad)).status_code, 400)

    def test_permissions(self):
        url = f'/api/events/{self.make_event().id}/'
        self.assertEqual(self.client.post('/api/events/', self.payload()).status_code, 401)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.patch(url, {'title': 'Hacked'}).status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 403)

    def test_filters(self):
        self.make_event(title='Django', price=30)
        self.make_event(title='Robots', price=80, category=self.ai)
        self.make_event(title='Hidden', is_active=False)
        for query, titles in {
            '': ['Django', 'Robots'], '?category=ai': ['Robots'], '?max_price=50': ['Django'],
            '?min_price=50': ['Robots'], '?search=djan': ['Django'],
        }.items():
            with self.subTest(query):
                results = self.client.get(f'/api/events/{query}').data['results']
                self.assertEqual([event['title'] for event in results], titles)
        self.assertEqual(self.client.get('/api/events/?max_price=abc').status_code, 400)

    def test_attend(self):
        url = f'/api/events/{self.make_event().id}/attend/'
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.post(url).status_code, 201)
        self.assertEqual(self.client.post(url).data['detail'], 'You are already registered.')
        self.client.force_authenticate(self.organizer)
        self.assertEqual(self.client.post(url).data['detail'], 'This event is full.')
