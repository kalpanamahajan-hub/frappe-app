# frappe-app

Frappe code for the QR & POS Receipt Portal (`pos_recon` app).

- `pos_recon/templates/includes/embedded_mode.html`: embedded layout used when the portal runs inside Kinetic (theme listener, hide-header flag, back handler)
- `pos_recon/www/`: portal pages (pos-portal, pos-masters, pos-transactions)
- `pos_recon/templates/includes/upload_page.html`: upload page
- `pos_recon/pos_reconciliation/portal_menu.py`: portal menu

Copy into `apps/pos_recon/` of your Frappe bench.
