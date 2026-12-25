# Test invoices

Lizo's accuracy is measured on 120 invoices: 60 in English and 60 in French. Half of them are clean files, and the others are scans and photos. All of them are synthetic, so no real person or company's data is used.

`manifest.json` lists each invoice with its link, its fingerprint (SHA-256) and the correct answers. The files are downloaded, never committed:

```
uv run python -m evaluation.download
```

## Two halves

- **tune** (67 files): used while improving Lizo.
- **report** (53 files): used only to publish results, so Lizo is not graded on invoices it was adjusted for.

Some files are the same invoice in several conditions. They share a `group`, and a whole group is always in the same half.

## Limits

- Synthetic invoices are more regular than real ones, so expect lower accuracy on real invoices.
- An early comparison of text readers and language models used all 120 files, before this split existed.

## Credits

Both datasets are published under the [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) licence. The files are unchanged. The answers were copied into our own format.

- French: [french-invoices-synthetic](https://huggingface.co/datasets/Sowmipriya/french-invoices-synthetic) by Sowmipriya
- English: [invoice-extraction-benchmark](https://huggingface.co/datasets/drew-ipp/invoice-extraction-benchmark) by drew-ipp
