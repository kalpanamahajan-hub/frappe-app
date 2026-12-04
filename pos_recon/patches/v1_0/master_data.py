"""Production master data copied from the legacy POS database (dates are month/day/year)."""

from datetime import datetime

OPEN_END = "3/31/2050"
GUEST = ("DZ with Customer", "DZ", "2024", "Y4")
NONE3 = (None, None, None)

# dept_id, name, sapgl, sappc, sapbankgl, date_from, date_to, document_type, cust_receipts_document_type, current_year, cust_invoice_document_type
DEPT_MASTER = [
	(1, "Hospital", "449922", "1110000", "251111", "08/01/21", OPEN_END, None, None, None, None),
	(1, "Hospital", "834821", "1110000", "251111", "08/01/21", OPEN_END, None, None, None, None),
	(3, "K G School", "834809", "1110000", "251111", "10/18/2021", OPEN_END, None, None, None, None),
	(4, "Campus School", "834800", "1110000", "251111", "10/18/2021", OPEN_END, None, None, None, None),
	(7, "Security", "834807", "1110000", "251111", "10/18/2021", OPEN_END, None, None, None, None),
	(6, "Library", "834802", "1110000", "251111", "04/01/21", OPEN_END, None, None, None, None),
	(2, "Gymkhana", "834803", "1110000", "251111", "3/29/2022", OPEN_END, None, None, None, None),
	(11, "Cash Section (Conference Purpose)", None, None, None, "01/01/22", OPEN_END, None, None, None, None),
	(12, "Cash Section (Main2)", None, None, None, "08/06/24", OPEN_END, None, None, None, None),
	(5, "Cash Section (Main)", None, "1110000", "251111", "01/08/21", OPEN_END, None, None, None, None),
	(8, "Guest House Padmavihar", "834815", "1110000", "251111", "04/01/21", OPEN_END, *GUEST),
	(8, "Guest House Padmavihar", "834816", "1110000", "251111", "04/01/21", OPEN_END, *GUEST),
	(9, "Guest House Jalvihar", "834815", "1110000", "251111", "04/01/21", OPEN_END, *GUEST),
	(9, "Guest House Jalvihar", "834816", "1110000", "251111", "04/01/21", OPEN_END, *GUEST),
	(10, "Guest House Vanvihar", "834815", "1110000", "251111", "04/01/21", OPEN_END, *GUEST),
	(10, "Guest House Vanvihar", "834816", "1110000", "251111", "04/01/21", OPEN_END, *GUEST),
	(13, "CONFERENCE-1", None, None, None, "06/12/24", OPEN_END, None, None, None, None),
	(14, "CONFERENCE-2", None, None, None, "5/21/2026", OPEN_END, None, None, None, None),
]

DEPT_USER_MAP = [
	(1, "353063"), (1, "i13084"), (3, "33031"), (4, "I02077"), (6, "I13098"), (8, "I04095"),
	(9, "I04095"), (10, "I04095"), (6, "I10084"), (2, "I00105"), (5, "misc.cash.iitb"),
	(7, "10002056"), (1, "10002124"), (11, "misc.cash.iitb"), (12, "misc.cash.iitb"),
	(7, "I02070"), (3, "I02088"), (3, "30006110"),
]  # fmt: skip

SAP_MASTER = [
	("834803", "Swimming Club/Students Gymkhana – Receipts"),
	("1110000", "IITB Main"),
	("1120000", "IITB IRCC"),
	("1130000", "IITB Donation"),
	("251111", "SBI - IITB Main - Receipts Clearing - 10725729128"),
	("252111", "SBI - IRCC - Receipts Clearing - 10725729173"),
	("253111", "SBI - Donation - Receipts Clearing - 10725730111"),
	("449922", "COVID VACCINATION"),
	("834821", "Medical Receipts - Non-Entitled Charges"),
	("834800", "Campus School/Fees"),
]

SYSTEM_USERS = [  # empcode, name, role_id, active
	("I10085", "Sameer Hakim", 100, "Y"),
	("353063", "Nafisa Kazi", 30, "Y"),
	("i13084", "Poonam Suryakant Munankar", 30, "Y"),
	("30003283", "Komal Khedekar", 20, "Y"),
	("10001832", "Swati Nayak", 40, "Y"),
	("I08048", "Krishna Gawde", 40, "Y"),
	("I02077", "Kedare Sonali E", 30, "Y"),
	("I13098", "Swati S. Bhoir", 30, "Y"),
	("I04095", "Sanjay Bhingarde", 30, "Y"),
	("I10084", "Bhagwan Krishnaji Nagapure", 30, "Y"),
]

TID_DEPT_MAP = [  # tid, dept_id, date_from, date_to
	("MH077295", 1, "08/01/21", OPEN_END), ("MH077294", 1, "08/01/21", OPEN_END),
	("MH101917", 7, "10/18/2021", OPEN_END), ("MH126482", 10, "10/18/2021", OPEN_END),
	("MH134942", 8, "10/18/2021", OPEN_END), ("MH140510", 9, "10/18/2021", OPEN_END),
	("MH119185", 4, "10/18/2021", OPEN_END), ("MH063543", 8, "04/01/21", OPEN_END),
	("MH052544", 8, "04/01/21", OPEN_END), ("MH050350", 9, "04/01/21", OPEN_END),
	("MH058794", 10, "04/01/21", OPEN_END), ("MH129575", 6, "04/01/21", OPEN_END),
	("QH334098", 6, "04/01/21", OPEN_END), ("MH112029", 7, "11/01/21", OPEN_END),
	("MH077289", 4, "08/01/21", OPEN_END), ("MH077292", 3, "08/01/21", OPEN_END),
	("MH077296", 5, "08/01/21", OPEN_END), ("MH095236", 5, "10/18/2021", OPEN_END),
	("MH099422", 8, "10/18/2021", OPEN_END), ("MH114535", 3, "10/18/2021", OPEN_END),
	("MH123099", 2, "10/18/2021", OPEN_END), ("MH051740", 5, "01/08/21", OPEN_END),
	("MH123099", 2, "3/29/2022", OPEN_END), ("MH123099", 2, "3/29/2022", OPEN_END),
	("MH105784", 7, "09/09/22", OPEN_END), ("MH101479", 1, "7/29/2023", OPEN_END),
	("MH101479", 11, "11/01/22", "7/28/2023"), ("MH137043", 1, "7/26/2024", OPEN_END),
	("MH125514", 1, "07/06/24", OPEN_END), ("MH095780", 12, "08/06/24", OPEN_END),
	("MH122322", 13, "12/05/24", "12/08/24"), ("MH125438", 1, "10/18/2021", "3/31/2026"),
	("MH111601", 13, "04/01/26", OPEN_END), ("MH125438", 14, "04/01/26", OPEN_END),
	("MH130721", 7, "04/01/26", OPEN_END), ("MH122322", 7, "04/01/26", OPEN_END),
]  # fmt: skip

_M = {"41846": "02W000000041846", "51645": "02W000000051645", "41913": "02W000000041913",
	"57138": "02W000000057138", "44493": "02W000000044493", "68408": "02W000000068408",
	"43558": "02W000000043558", "51896": "02W000000051896"}  # fmt: skip
TID_MASTER = [  # mid, tid
	(_M["41846"], "MH077295"), (_M["41846"], "MH077294"), (_M["41846"], "MH125438"),
	(_M["41846"], "MH129575"), (_M["41846"], "MH101917"), (_M["41846"], "MH112029"),
	(_M["51645"], "MH126482"), (_M["41913"], "MH140510"), (_M["57138"], "MH134942"),
	(_M["41846"], "MH119185"), (_M["57138"], "MH063543"), (_M["41913"], "MH050350"),
	(_M["44493"], "MH052544"), (_M["51645"], "MH058794"), (_M["68408"], "QH334098"),
	(_M["41846"], "MH077289"), (_M["41846"], "MH077292"), (_M["41846"], "MH077296"),
	(_M["43558"], "MH095236"), (_M["44493"], "MH099422"), (_M["41846"], "MH114535"),
	(_M["41846"], "MH123099"), (_M["43558"], "MH051740"), (_M["41846"], "MH105784"),
	(_M["43558"], "MH137043"), (_M["51896"], "MH125514"), (_M["43558"], "MH095780"),
	(_M["43558"], "MH122322"), (_M["41846"], "MH111601"), (_M["43558"], "MH130721"),
]  # fmt: skip


def to_date(text):
	"""US month/day/year, with 2-digit years meaning 20xx."""
	if not text:
		return None
	pattern = "%m/%d/%y" if len(text.split("/")[-1]) == 2 else "%m/%d/%Y"
	return datetime.strptime(text, pattern).date().isoformat()
