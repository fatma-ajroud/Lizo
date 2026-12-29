# Test invoices

Lizo's accuracy is measured on 120 invoices: 60 in English and 60 in French. Each language has 30 clean PDFs, 15 scans and 15 photos, so the two can be compared. All of them are synthetic, so no real person or company's data is used.

`manifest.json` lists each invoice with its link, its fingerprint (SHA-256) and the correct answers. The files are downloaded, except the 10 PDFs in `files/`, which have no link of their own. Run every command on this page from the `backend` folder:

```
uv run python -m evaluation.download
```

## Two halves

- **tune** (64 files): used while improving Lizo.
- **report** (56 files): used only to publish results, so Lizo is not graded on invoices it was adjusted for.

Some files are the same invoice in several conditions, and some sellers sent several invoices. Everything from one seller is always in the same half. In each half, English and French have the same number of clean PDFs, scans and photos.

## Measure accuracy

```
uv run python -m evaluation --split tune --pipeline rules
```

Each value gets one of four outcomes:

- **correct**: amounts, dates and currencies must match exactly. Invoice numbers may only differ in capitals and punctuation. Seller names may have a misread letter (90% similar).
- **wrong**: a different value, or a value the invoice does not show.
- **missing**: Lizo gave no answer, but the invoice shows one.
- **correctly empty**: Lizo gave no answer, and the invoice shows none.

The figure to watch is **verified but wrong**: how often a value that Lizo marked Verified is wrong.

The pipelines:

- `empty` answers nothing. It is the starting point that every real pipeline must beat.
- `rules` reads the labels printed on the invoice. It only reads PDFs, so every picture counts as missing.

## Limits

- Only seven invoices miss a value: six show no single tax amount, and four show no net. This is too few to measure how often Lizo invents a value that is not there.
- **Net** is the subtotal printed on the invoice. On 15 invoices, net plus tax does not equal the total, because of a discount, shipping, a credit, or a mistake made on purpose.
- **Tax** is the sum of the printed tax lines when an invoice has several rates.
- No test invoice is in Tunisian dinars, and all the French ones are in euros.
- Synthetic invoices are more regular than real ones, so expect lower accuracy on real invoices.
- An early comparison of text readers and language models used the first version of this list, before the two halves existed.

## Credits

The files are unchanged. The answers were copied into our own format, and corrected where the invoice does not print the value.

| Files | Source | Author | Licence |
|---|---|---|---|
| English | [invoice-extraction-benchmark](https://huggingface.co/datasets/drew-ipp/invoice-extraction-benchmark) | drew-ipp | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| French scans and photos | [french-invoices-synthetic](https://huggingface.co/datasets/Sowmipriya/french-invoices-synthetic) | Sowmipriya | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| 20 French PDFs | [demo-extraction-factures](https://github.com/yassine1g1a-ctrl/demo-extraction-factures) | Yassine Taharaste | [MIT](https://github.com/yassine1g1a-ctrl/demo-extraction-factures/blob/4049da2a2fcbdd8b1ab7ed1ba6e79bfa61a7fae3/LICENSE) |
| 10 French PDFs, in `files/` | [Company-document-dataset-v2](https://huggingface.co/datasets/AyoubChLin/Company-document-dataset-v2) | AyoubChLin | [Apache 2.0](files/LICENSE) |
