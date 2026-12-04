from frappe.tests import UnitTestCase

from pos_recon.www.pos_portal import get_links


class TestPortalLinks(UnitTestCase):
	def test_menu_order_and_targets(self):
		links = get_links(can_upload=True, can_manage=True)
		self.assertEqual(
			[(link["url"], link["icon"]) for link in links],
			[
				("/pos-upload", "upload"),
				("/pos-transactions", "list"),
				("/pos-receipt-upload", "data"),
				("/pos-masters", "masters"),
			],
		)

	def test_upload_option_needs_create_permission(self):
		self.assertNotIn("/pos-upload", [link["url"] for link in get_links(can_upload=False)])

	def test_logs_link_is_for_administrators_only(self):
		self.assertNotIn("/pos-logs", [link["url"] for link in get_links(can_upload=True, can_manage=True)])
		self.assertEqual(get_links(can_view_logs=True)[-1]["url"], "/pos-logs")
