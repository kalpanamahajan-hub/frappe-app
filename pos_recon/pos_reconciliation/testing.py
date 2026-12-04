import frappe

TEST_DEPT_ID = 9001
TEST_TID = "_TESTTID1"


def get_or_insert(doctype, name, **values):
	if frappe.db.exists(doctype, name):
		return frappe.get_doc(doctype, name)
	return frappe.get_doc(doctype=doctype, **values).insert()


def make_department(dept_id=TEST_DEPT_ID, bank_account="_BANK"):
	if not frappe.db.exists("Pos Dept Master", {"dept_id": dept_id}):
		if bank_account:
			get_or_insert("Pos Sap Master", bank_account, sapid=bank_account, sapdesc="Test bank")
		frappe.get_doc(
			doctype="Pos Dept Master", dept_id=dept_id, dept_name=f"_Test Dept {dept_id}", sapbankgl=bank_account
		).insert()


def make_terminal(tid=TEST_TID, dept_id=TEST_DEPT_ID, date_from="2026-01-01", bank_account="_BANK"):
	terminal = get_or_insert("Pos Tid Master", tid, tid=tid, mid="_TESTMID")
	if not frappe.db.exists("Pos Tid Dept Map", {"tid": tid}):
		make_department(dept_id, bank_account)
		frappe.get_doc(
			doctype="Pos Tid Dept Map", tid=tid, dept_id=dept_id, date_from=date_from
		).insert()
	return terminal


def make_receipt(rrn, amount):
	return frappe.get_doc(
		doctype="Pos Receipt Details", rrn=rrn, doc_date="2026-11-01", totalamount=amount
	).insert()


def make_recon(rrn, amount, tid=TEST_TID):
	return frappe.get_doc(
		doctype="Pos Recon", rrn=rrn, tid=tid, trandate="2026-11-01", totalamount=amount
	).insert()
