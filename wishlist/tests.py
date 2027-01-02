from http import HTTPStatus

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from wishlist.models import Gift


class HealthTests(SimpleTestCase):
    def test_health(self):
        response = self.client.get("/healthz", headers={"host": "127.0.0.1:8000"})
        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.assertEqual(response.content, b"ok\n")
        self.assertEqual(response.headers["Content-Type"], "text/plain")
        self.assertIn("no-store", response.headers["Cache-Control"])


@override_settings(LANGUAGE_CODE="en", LANGUAGES=[("en", "English")])
class WishlistTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(username="alice", first_name="Alice")
        cls.shopper = User.objects.create_user(username="bob", first_name="Bob")
        cls.other_shopper = User.objects.create_user(
            username="carol",
            first_name="Carol",
        )


class NavigationTests(WishlistTestCase):
    def test_wishlist_routes_require_login(self):
        gift = Gift.objects.create(owner=self.owner, title="Board game")
        urls = [
            "/",
            "/create/",
            "/buy/",
            "/alice/",
            gift.get_absolute_url(),
            gift.get_buy_url(),
            gift.get_revoke_url(),
            gift.get_edit_url(),
            gift.get_delete_url(),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertRedirects(
                    self.client.get(url),
                    f"/login/?next={url}",
                    fetch_redirect_response=False,
                )

    def test_login_returns_to_requested_page_and_logout_ends_session(self):
        self.owner.set_password("test-password")
        self.owner.save()
        login_url = "/login/?next=/alice/"

        response = self.client.get(login_url)
        self.assertTemplateUsed(response, "registration/login.html")
        self.assertContains(response, 'name="next" value="/alice/"')

        response = self.client.post(
            login_url,
            {"username": "alice", "password": "wrong", "next": "/alice/"},
        )
        self.assertContains(response, "Your username and password didn't match.")
        self.assertContains(response, 'class="errorlist nonfield"')
        self.assertContains(response, 'name="username" value="alice"')
        self.assertContains(response, 'name="next" value="/alice/"')
        self.assertNotIn("_auth_user_id", self.client.session)

        response = self.client.post(
            login_url,
            {"username": "alice", "password": "test-password", "next": "/alice/"},
        )
        self.assertRedirects(response, "/alice/")

        response = self.client.post("/logout/")
        self.assertTemplateUsed(response, "registration/logged_out.html")
        self.assertContains(response, "You have been logged out.")
        self.assertRedirects(
            self.client.get("/alice/"),
            "/login/?next=/alice/",
            fetch_redirect_response=False,
        )

    def test_navigation_lists_active_users(self):
        User.objects.create_user(username="inactive", is_active=False)
        self.client.force_login(self.owner)

        response = self.client.get("/")
        self.assertCountEqual(
            response.context["all_users"],
            [self.owner, self.shopper, self.other_shopper],
        )
        self.assertContains(response, '<a href="/bob">Bob</a>', html=True)
        self.assertNotContains(response, 'href="/inactive"')
        self.assertNotContains(response, 'href="/admin/"')

    def test_admin_lists_and_filters_gifts(self):
        admin = User.objects.create_superuser(username="admin")
        public = Gift.objects.create(owner=self.owner, title="Public board game")
        private = Gift.objects.create(
            owner=self.owner,
            buyer=self.shopper,
            title="Private surprise",
            private=True,
        )
        self.client.force_login(admin)
        self.assertContains(self.client.get("/"), 'href="/admin/"')

        url = reverse("admin:wishlist_gift_changelist")
        response = self.client.get(url)
        self.assertCountEqual(response.context["cl"].result_list, [public, private])
        response = self.client.get(url, {"private__exact": "1"})
        self.assertEqual(list(response.context["cl"].result_list), [private])


class GiftListTests(WishlistTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.unclaimed = Gift.objects.create(
            owner=cls.owner,
            title="Puzzle",
            priority=1,
        )
        cls.claimed = Gift.objects.create(
            owner=cls.owner,
            buyer=cls.shopper,
            title="Tent",
            priority=4,
            price=60,
        )
        cls.taken = Gift.objects.create(
            owner=cls.owner,
            buyer=cls.other_shopper,
            title="Gloves",
            priority=2,
        )
        cls.reminder = Gift.objects.create(
            owner=cls.owner,
            buyer=cls.shopper,
            title="Private surprise",
            priority=5,
            private=True,
        )
        cls.hidden = Gift.objects.create(
            owner=cls.owner,
            buyer=cls.other_shopper,
            title="Hidden reminder",
            private=True,
        )
        cls.own = Gift.objects.create(owner=cls.shopper, title="Cookbook")

    def setUp(self):
        self.client.force_login(self.shopper)

    def test_overview_groups_gifts_by_owner_and_orders_by_priority(self):
        response = self.client.get("/")
        self.assertTemplateUsed(response, "overview.html")
        self.assertEqual(
            list(response.context["gifts"]),
            [self.reminder, self.claimed, self.taken, self.unclaimed, self.own],
        )
        self.assertContains(response, '<a href="/alice/">Alice</a>', html=True)
        self.assertContains(response, 'href="/create/?for=alice"')
        self.assertContains(response, 'href="/create/"', count=2)
        self.assertNotContains(response, self.hidden.title)

    def test_add_link_preserves_plus_in_recipient_username(self):
        self.owner.username = "ana+books"
        self.owner.save(update_fields=["username"])
        link = "/create/?for=ana%2Bbooks"

        for path in ("/", "/ana+books/"):
            with self.subTest(path=path):
                self.assertContains(self.client.get(path), f'href="{link}"')

        response = self.client.get(link)
        self.assertEqual(response.context["foruser"], self.owner)

    def test_userlist_filters_gifts_and_shows_actions_for_the_viewer(self):
        response = self.client.get("/alice/")
        self.assertTemplateUsed(response, "userlist.html")
        self.assertEqual(response.context["listuser"], self.owner)
        self.assertEqual(
            list(response.context["gifts"]),
            [self.reminder, self.claimed, self.taken, self.unclaimed],
        )
        for gift, actions in (
            (self.unclaimed, {"buy"}),
            (self.claimed, {"revoke"}),
            (self.taken, set()),
            (self.reminder, {"edit", "delete"}),
        ):
            self.assert_gift_actions(response, gift, actions)
        for label in ("Private", "Buying", "Taken"):
            with self.subTest(badge=label):
                self.assertContains(
                    response,
                    f'<span class="badge">{label}</span>',
                    html=True,
                )
        self.assertContains(response, 'href="/create/?for=alice"')
        self.assertNotContains(response, self.hidden.title)

    def test_own_list_shows_own_actions_and_add_link(self):
        response = self.client.get("/bob/")
        self.assertEqual(list(response.context["gifts"]), [self.own])
        self.assert_gift_actions(response, self.own, {"edit", "delete"})
        self.assertContains(response, 'href="/create/"', count=2)

    def test_recipient_does_not_see_private_gifts_in_own_list(self):
        self.client.force_login(self.owner)
        response = self.client.get("/alice/")
        self.assertEqual(
            list(response.context["gifts"]),
            [self.claimed, self.taken, self.unclaimed],
        )
        self.assertNotContains(response, self.reminder.title)
        self.assertNotContains(response, self.hidden.title)

    def test_buying_list_only_shows_current_buyers_gifts(self):
        response = self.client.get("/buy/")
        self.assertTemplateUsed(response, "buylist.html")
        self.assertEqual(list(response.context["gifts"]), [self.reminder, self.claimed])
        self.assertContains(response, '<a href="/alice/">Alice</a>', count=2, html=True)

    def test_unknown_user_returns_404(self):
        self.assertEqual(self.client.get("/unknown/").status_code, HTTPStatus.NOT_FOUND)

    def test_priority_indicators_and_price_render_in_list(self):
        response = self.client.get("/")
        for label, symbol, emphasis in (
            ("Very low", "↓", " priority-strong"),
            ("Low", "↓", ""),
            ("Standard", "\N{MINUS SIGN}", ""),
            ("High", "↑", ""),
            ("Very high", "↑", " priority-strong"),
        ):
            with self.subTest(priority=label):
                self.assertContains(
                    response,
                    f'<abbr class="priority-marker{emphasis}" title="{label}">'
                    f'<span aria-hidden="true">{symbol}</span>'
                    f'<span class="visually-hidden">{label}</span></abbr>',
                    html=True,
                )
        self.assertContains(response, "<td>60</td>", html=True)
        self.assertContains(response, '<abbr title="Not defined">-</abbr>', html=True)

    def test_list_renders_a_legacy_priority_without_a_matching_choice(self):
        Gift.objects.create(owner=self.owner, title="Old gift", priority=6)
        response = self.client.get("/alice/")
        self.assertContains(response, '<abbr title="6">6</abbr>', html=True)

    def assert_gift_actions(self, response, gift, visible_actions):
        for action in ("buy", "revoke", "edit", "delete"):
            with self.subTest(gift=gift.title, action=action):
                href = f'href="{gift.get_absolute_url(action)}"'
                if action in visible_actions:
                    self.assertContains(response, href)
                else:
                    self.assertNotContains(response, href)


class GiftDetailTests(WishlistTestCase):
    def setUp(self):
        self.client.force_login(self.shopper)

    def test_detail_renders_gift_fields_and_buyers_notice(self):
        gift = Gift.objects.create(
            owner=self.owner,
            buyer=self.shopper,
            title="Camping light",
            description="A **bright** light.",
            price=27,
            url="https://example.com/light",
            priority=4,
        )
        response = self.client.get(gift.get_absolute_url())
        self.assertTemplateUsed(response, "gift.html")
        self.assertContains(response, "<h1>Camping light</h1>", html=True)
        self.assertContains(
            response,
            "<p>A <strong>bright</strong> light.</p>",
            html=True,
        )
        self.assertContains(response, "<td>Alice</td>", html=True)
        self.assertContains(response, "<td>27</td>", html=True)
        self.assertContains(response, "<td>High</td>", html=True)
        self.assertContains(
            response,
            '<a href="https://example.com/light">https://example.com/light</a>',
            html=True,
        )
        self.assertContains(response, "You are currently marked as buyer of this gift.")

    def test_detail_hides_unset_optional_fields(self):
        gift = Gift.objects.create(owner=self.owner, title="Puzzle")
        response = self.client.get(gift.get_absolute_url())
        self.assertNotContains(response, "Estimated price:")
        self.assertNotContains(response, "More details:")
        self.assertNotContains(response, "marked as bought")

    def test_detail_shows_when_gift_is_bought_by_someone_else(self):
        gift = Gift.objects.create(
            owner=self.owner,
            buyer=self.other_shopper,
            title="Tent",
        )
        response = self.client.get(gift.get_absolute_url())
        self.assertContains(response, "This item is marked as bought.")
        self.assertNotContains(response, "You are currently marked as buyer")

    def test_gift_routes_reject_missing_gifts_and_wrong_owners(self):
        gift = Gift.objects.create(owner=self.owner, title="Puzzle")
        for route in ("gift", "buy", "revoke", "edit", "delete"):
            for userid, giftid in (
                (self.owner.username, gift.pk + 1),
                (self.shopper.username, gift.pk),
            ):
                with self.subTest(route=route, userid=userid, giftid=giftid):
                    url = reverse(route, kwargs={"userid": userid, "giftid": giftid})
                    self.assertEqual(
                        self.client.get(url).status_code,
                        HTTPStatus.NOT_FOUND,
                    )
        gift.refresh_from_db()
        self.assertIsNone(gift.buyer)


class GiftFormTests(WishlistTestCase):
    def setUp(self):
        self.client.force_login(self.shopper)

    def test_own_gift_form_is_unbound(self):
        response = self.client.get("/create/")
        self.assertTemplateUsed(response, "create.html")
        self.assertIsNone(response.context["foruser"])
        self.assertFalse(response.context["form"].is_bound)
        self.assertEqual(response.context["form"]["priority"].value(), 3)

    def test_recipient_form_includes_the_recipient_and_private_gift_notice(self):
        response = self.client.get("/create/", {"for": self.owner.username})
        self.assertEqual(response.context["foruser"], self.owner)
        self.assertContains(response, 'name="for" value="alice"')
        self.assertContains(response, "It will be visible for you only")
        self.assertContains(response, 'class="alert alert-info"')

    def test_create_public_gift_for_self(self):
        response = self.client.post(
            "/create/",
            {"title": "Cookbook", "description": "**Recipes**", "priority": 3},
            follow=True,
        )
        self.assertRedirects(response, "/")
        self.assertContains(response, "Gift &quot;Cookbook&quot; created.")
        self.assertContains(response, 'class="alert alert-success"')
        gift = Gift.objects.get()
        self.assertEqual(gift.owner, self.shopper)
        self.assertIsNone(gift.buyer)
        self.assertFalse(gift.private)
        self.assertEqual(gift.description_html, "<p><strong>Recipes</strong></p>")

    def test_create_private_gift_for_another_user(self):
        for url, recipient in (
            ("/create/?for=alice", {}),
            ("/create/", {"for": "alice"}),
        ):
            with self.subTest(url=url):
                response = self.client.post(
                    url,
                    {"title": "Surprise", "priority": 3, **recipient},
                )
                self.assertRedirects(response, "/")
        self.assertEqual(Gift.objects.count(), 2)
        self.assertEqual(
            Gift.objects.filter(
                owner=self.owner,
                buyer=self.shopper,
                private=True,
            ).count(),
            2,
        )

    def test_invalid_create_shows_errors_and_preserves_recipient(self):
        response = self.client.post(
            "/create/",
            {
                "for": self.owner.username,
                "title": "",
                "url": "not a URL",
                "price": "expensive",
                "priority": 6,
            },
        )
        self.assertTemplateUsed(response, "create.html")
        self.assertEqual(response.context["foruser"], self.owner)
        form = response.context["form"]
        for field, code in (
            ("title", "required"),
            ("url", "invalid"),
            ("price", "invalid"),
            ("priority", "invalid_choice"),
        ):
            with self.subTest(field=field):
                self.assertTrue(form.has_error(field, code))
        self.assertContains(response, "Gift not created!")
        self.assertContains(response, 'class="alert alert-danger error"')
        self.assertContains(response, 'name="for" value="alice"')
        self.assertContains(response, 'name="url" value="not a URL"')
        self.assertContains(response, 'aria-describedby="id_url_error"')
        self.assertContains(response, 'id="id_url_error"')
        self.assertFalse(Gift.objects.exists())

    def test_edit_prefills_form_and_updates_gift(self):
        gift = Gift.objects.create(
            owner=self.owner,
            buyer=self.shopper,
            private=True,
            title="Surprise",
            description="Original",
        )
        response = self.client.get(gift.get_edit_url())
        self.assertTemplateUsed(response, "edit.html")
        self.assertEqual(response.context["form"]["title"].value(), "Surprise")
        self.assertEqual(response.context["form"]["description"].value(), "Original")
        response = self.client.post(
            gift.get_edit_url(),
            {
                "title": "Camping light",
                "description": "*Rechargeable*",
                "url": "https://example.com/light",
                "price": 28,
                "priority": 5,
            },
            follow=True,
        )
        self.assertRedirects(response, "/")
        self.assertContains(response, "Gift &quot;Camping light&quot; updated.")
        gift.refresh_from_db()
        self.assertEqual(gift.title, "Camping light")
        self.assertEqual(gift.description, "*Rechargeable*")
        self.assertEqual(gift.description_html, "<p><em>Rechargeable</em></p>")
        self.assertEqual(gift.url, "https://example.com/light")
        self.assertEqual(gift.price, 28)
        self.assertEqual(gift.priority, 5)
        self.assertEqual(gift.owner, self.owner)
        self.assertEqual(gift.buyer, self.shopper)
        self.assertTrue(gift.private)

    def test_invalid_edit_leaves_saved_gift_unchanged(self):
        gift = Gift.objects.create(owner=self.shopper, title="Cookbook")
        response = self.client.post(
            gift.get_edit_url(),
            {"title": "Changed title", "priority": 0},
        )
        self.assertTemplateUsed(response, "edit.html")
        self.assertTrue(
            response.context["form"].has_error("priority", "invalid_choice"),
        )
        self.assertContains(response, "Gift not updated!")
        gift.refresh_from_db()
        self.assertEqual(gift.title, "Cookbook")
        self.assertEqual(gift.priority, 3)


class GiftActionTests(WishlistTestCase):
    def test_buy_and_revoke_update_the_buying_list(self):
        self.client.force_login(self.shopper)
        gift = Gift.objects.create(owner=self.owner, title="Puzzle")
        response = self.client.get(
            gift.get_buy_url(),
            HTTP_REFERER="/alice/",
            follow=True,
        )
        self.assertRedirects(response, "/alice/")
        self.assertContains(response, "Gift &quot;Puzzle&quot; marked as bought.")
        gift.refresh_from_db()
        self.assertEqual(gift.buyer, self.shopper)
        self.assertEqual(list(self.client.get("/buy/").context["gifts"]), [gift])

        response = self.client.get(
            gift.get_revoke_url(),
            HTTP_REFERER="/buy/",
            follow=True,
        )
        self.assertRedirects(response, "/buy/")
        self.assertContains(
            response,
            "Gift &quot;Puzzle&quot; no longer marked as bought.",
        )
        self.assertEqual(list(response.context["gifts"]), [])
        gift.refresh_from_db()
        self.assertIsNone(gift.buyer)

    def test_buy_and_revoke_redirect_to_overview_without_referrer(self):
        self.client.force_login(self.shopper)
        gift = Gift.objects.create(owner=self.owner, title="Puzzle")
        self.assertRedirects(self.client.get(gift.get_buy_url()), "/")
        self.assertRedirects(self.client.get(gift.get_revoke_url()), "/")

    def test_delete_removes_gift(self):
        self.client.force_login(self.owner)
        gift = Gift.objects.create(owner=self.owner, title="Puzzle")
        response = self.client.get(gift.get_delete_url(), follow=True)
        self.assertRedirects(response, "/")
        self.assertContains(response, "Gift &quot;Puzzle&quot; deleted.")
        self.assertFalse(Gift.objects.filter(pk=gift.pk).exists())
        self.assertEqual(
            self.client.get(gift.get_absolute_url()).status_code,
            HTTPStatus.NOT_FOUND,
        )


class GiftModelTests(WishlistTestCase):
    def test_gift_defaults_string_representation_and_urls(self):
        gift = Gift.objects.create(owner=self.owner, title="Puzzle")
        self.assertEqual(str(gift), "Puzzle (Alice)")
        self.assertEqual(gift.priority, 3)
        self.assertFalse(gift.private)
        self.assertIsNone(gift.buyer)
        self.assertIsNone(gift.price)
        self.assertEqual(gift.description_html, "")
        detail = f"/alice/{gift.pk}/"
        self.assertEqual(gift.get_absolute_url(), detail)
        self.assertEqual(gift.get_buy_url(), f"{detail}buy/")
        self.assertEqual(gift.get_revoke_url(), f"{detail}revoke/")
        self.assertEqual(gift.get_edit_url(), f"{detail}edit/")
        self.assertEqual(gift.get_delete_url(), f"{detail}delete/")

    def test_deleting_buyer_clears_the_buyer(self):
        gift = Gift.objects.create(owner=self.owner, buyer=self.shopper, title="Tent")
        self.shopper.delete()
        gift.refresh_from_db()
        self.assertIsNone(gift.buyer)

    def test_deleting_owner_removes_their_gifts(self):
        gift = Gift.objects.create(owner=self.owner, title="Tent")
        self.owner.delete()
        self.assertFalse(Gift.objects.filter(pk=gift.pk).exists())
