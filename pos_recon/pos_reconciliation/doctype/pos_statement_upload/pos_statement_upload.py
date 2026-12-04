from frappe.model.document import Document


class PosStatementUpload(Document):
	"""One uploaded bank statement file and how many of its rows were new."""
