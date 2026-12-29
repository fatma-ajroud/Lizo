"""The labels printed on English and French invoices, and what each one announces.

They are written the way normalize_text writes them: "N° de T.V.A." is "no de tva".
For each field, the first group is the most reliable one, and the last group the least.
"""

from app.extraction.types import FieldName

LABELS: dict[FieldName, tuple[tuple[str, ...], ...]] = {
    FieldName.NUMBER: (
        (
            "invoice no", "invoice number", "invoice num", "invoice id", "inv no", "inv number",
            "facture no", "no de facture", "no facture", "numero de facture", "numero facture",
            "facture numero",
        ),
        ("numero", "document no", "document number"),
        ("ref", "reference", "invoice", "facture", "no"),
    ),
    FieldName.ISSUE_DATE: (
        (
            "invoice date", "date of invoice", "issue date", "date of issue", "date issued",
            "issued on", "date de facture", "date de la facture", "date facture",
            "date de facturation", "date d emission", "emise le", "emis le", "facture du",
        ),
        ("date", "issued", "le"),
    ),
    FieldName.CURRENCY: (("currency", "invoice currency", "devise", "monnaie"),),
    FieldName.NET: (
        (
            "total ht", "total hors taxes", "total hors taxe", "total hors tva", "montant ht",
            "montant total ht", "montant hors taxes", "total net ht", "net ht", "total h t",
            "total excl vat", "total excluding vat", "total ex vat", "total before tax",
            "total excl tax", "total excluding tax", "total net", "net total", "net amount",
            "taxable amount",
        ),
        ("subtotal", "sub total", "sous total", "sous total ht"),
    ),
    FieldName.TAX: (
        (
            "total tva", "montant tva", "montant de la tva", "tva", "total taxes", "taxes",
            "total vat", "vat amount", "vat total", "vat", "btw", "sales tax", "total tax",
            "tax amount", "tax total", "tax", "gst", "hst", "pst", "qst", "tps", "tvq",
        ),
    ),
    FieldName.TOTAL: (
        (
            "total ttc", "montant ttc", "montant total ttc", "total toutes taxes",
            "total toutes taxes comprises", "montant total", "total general", "grand total",
            "invoice total", "total invoice amount", "total incl vat", "total including vat",
            "total inc vat", "total incl tax", "total including tax", "total amount",
        ),
        ("total",),
        (
            "amount due", "total due", "balance due", "total payable", "amount payable",
            "net a payer", "montant a payer", "total a payer", "reste a payer",
        ),
    ),
}  # fmt: skip

# These look like the labels above, but announce something that Lizo does not read.
OTHER_LABELS: tuple[str, ...] = (
    # Dates
    "due date", "date due", "payment due", "due on", "delivery date", "order date", "ship date",
    "date limite", "date limite de paiement", "date d echeance", "echeance", "a regler avant le",
    "a payer avant le", "date de livraison", "date de commande", "livre le",
    # Numbers
    "po number", "po no", "order no", "order number", "account no", "account number",
    "supplier inv no", "supplier invoice no", "customer no", "file ref", "trip ref", "load ref",
    "votre ref", "votre reference", "your ref", "your reference", "no commande",
    "no de commande", "no client", "no de client", "credited invoice no",
    # Tax registration
    "vat no", "vat number", "vat reg", "vat reg no", "vat id", "tax id", "tax no", "tax number",
    "no tva", "no de tva", "numero de tva", "tva intra", "tva intracom", "tva intracommunautaire",
    "tva non applicable", "gst no", "gst number",
    # Amounts
    "withholding tax", "net amount due", "total discount", "total remise", "total quantity",
    "total weight", "retenue a la source", "tax invoice", "vat invoice", "total tva incluse",
)  # fmt: skip

# What is written above the address of the customer, who is not the seller.
CUSTOMER_LABELS: tuple[str, ...] = (
    "bill to", "billed to", "invoice to", "invoiced to", "sold to", "ship to", "deliver to",
    "customer", "client", "destinataire", "facture a", "facturer a", "adresse de facturation",
    "adresse de livraison", "livre a", "a l attention de",
)  # fmt: skip

# How a company's name ends.
LEGAL_FORMS = frozenset({
    "sarl", "sas", "sasu", "sa", "sci", "snc", "eurl", "ei", "eirl", "scop", "gie", "suarl",
    "ltd", "limited", "llc", "inc", "incorporated", "corp", "corporation", "co", "plc", "llp",
    "lp", "cc", "bv", "nv", "gmbh",
})  # fmt: skip
