# Test invoices

Lizo's accuracy is measured on 120 invoices: 60 in English and 60 in French. Half of them are clean files, and the others are scans and photos. All of them are synthetic, so no real person or company's data is used.

`manifest.json` lists each invoice with its link, its fingerprint (SHA-256) and the correct answers. The files are downloaded, never committed. Run every command on this page from the `backend` folder:

```
uv run python -m evaluation.download
```

## Two halves

- **tune** (69 files): used while improving Lizo.
- **report** (51 files): used only to publish results, so Lizo is not graded on invoices it was adjusted for.

Some files are the same invoice in several conditions, and some sellers sent several invoices. Everything from one seller is always in the same half.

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

- Every test invoice shows all seven values, so these results do not measure how often Lizo invents a value that is not there.
- **Net** is the subtotal printed on the invoice. On seven invoices, net plus tax does not equal the total, because of a discount, shipping or a credit.
- Synthetic invoices are more regular than real ones, so expect lower accuracy on real invoices.
- An early comparison of text readers and language models used all 120 files, before this split existed.

## Credits

Both datasets are published under the [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) licence. The files are unchanged. The answers were copied into our own format.

- French: [french-invoices-synthetic](https://huggingface.co/datasets/Sowmipriya/french-invoices-synthetic) by Sowmipriya
- English: [invoice-extraction-benchmark](https://huggingface.co/datasets/drew-ipp/invoice-extraction-benchmark) by drew-ipp
