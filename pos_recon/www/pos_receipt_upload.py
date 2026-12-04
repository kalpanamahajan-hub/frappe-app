from frappe import _

from pos_recon.www.pos_upload import set_upload_context

no_cache = 1


def get_context(context):
	set_upload_context(
		context,
		"/pos-receipt-upload",
		"Pos Recon",
		{
			"title": _("Upload Non-PI Receipt Data"),
			"method": "pos_recon.pos_reconciliation.receipt_upload.upload_receipts",
			"redirect": "/pos-transactions?status=Recorded In SAP",
			"tabs": [
				{"label": _("Upload Non-PI Receipt Data"), "url": "/pos-receipt-upload", "active": True},
				{"label": _("View Receipt Data"), "url": "/pos-transactions?status=Recorded In SAP"},
			],
			"hint": _("Please select a CSV or Excel (.xlsx) file with the columns RRN and receipt_docno. File size should not be more than 1MB"),
			"notes": [
				_("Kindly upload the ERP receipt numbers in CSV or Excel (.xlsx) format with two columns: RRN and receipt_docno."),
				_("After the upload you will see the Recorded In SAP transactions with their ERP document numbers."),
				_("Reuploading an RRN updates its receipt number. RRNs already recorded through SAP are skipped."),
			],
		},
	)
