# Saved search index, version 1

`Index.save()` returns files for a static site to publish in one folder. `SearchReader` reads them, and this page describes them for clients in other languages.

A client fetches `search.bin` once, plans a query from it, then fetches the few postings and page files that query needs.

| File | Holds | Cache |
| --- | --- | --- |
| `search.bin` | Scopes, section lengths, every word and the file tables | Revalidate |
| `p<i>-<build>.bin` | Postings of a run of words, 4 KiB or one long word | Forever |
| `d<i>-<build>.bin` | Titles, routes and headings of 8 pages | Forever |

`<i>` counts from zero and `<build>` is the root's build number as eight lowercase hexadecimal digits. The number covers the content of every file, so a new build never reuses a name for different data. Equal documents save to equal bytes. Serve the files compressed: the sizes in the verification notes assume gzip.

## Conventions

- `u8` is a byte and `u32` is four bytes, little-endian.
- `varint` is a LEB128 number below 2^32 in its shortest form. Refuse a longer spelling.
- `text` is a `varint` byte length and that many bytes of UTF-8.
- Checksums are CRC-32 as in gzip and zlib.
- Refuse a file on any checksum mismatch, out-of-range number, invalid UTF-8 or leftover byte.

## Root file

1. The bytes `BDSX` and `0x01`, the version.
2. `u32` checksum of everything after it.
3. `u32` build number.
4. Scopes: `varint` count, then `text` version and `text` locale for each.
5. Pages in order of page id, compared as bytes: `varint` count, then each page's scope as a `varint` index, then each page's `varint` number of sections, at least one. Sections are numbered from zero across all pages.
6. One `u8` per section, the length step of its body, 0 to 15.
7. Words: `varint` count, then one `u8` count step per word, then the words as below.
8. Scope sets: `varint` count, then for each a `varint` size and that many ascending `varint` scope indexes. Then one `varint` set index per word, naming the scopes it occurs in.
9. Postings files: `varint` count, then the `varint` number of words in each. Words fill the files in order.

There are `ceil(pages / 8)` page files.

**Count step** `s` says how many sections hold a word, as a power of two: a count from `2^(s-1)` to `2^s - 1`. Plan with `2^(s-1)`. Exact counts come with the postings.

**Words** ascend by bytes, which never fall below 32. Each word is a mark, then the bytes that differ from the word before it. A mark of 1 to 30 means this word shares `previous shared length + mark - 16` bytes with the word before. A mark of 31 is followed by a `u8` with the shared length itself. The first word starts from a previous shared length of zero. A zero byte ends the list.

**Length steps** stand for 0, 4, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512 and 1024 words, rounded down.

## Postings and page files

Both end with a `u32` checksum of the file's name followed by the bytes before the checksum. One file therefore can't stand in for another.

A **postings file** holds, for each of its words, a `varint` number of postings and then the postings, ascending by section:

- `varint` head. The section is `previous section + 1 + head / 2`, where the previous section starts at -1.
- If the head is even, the word occurs once in the body.
- If the head is odd, a `varint` follows with `heading * 256 + body * 8 + code`, the capped number of times the word occurs in each field: up to 3, 31 and 7. If `heading` isn't zero, a `u8` follows with the number of words in the section's heading, up to 15.

A **page file** holds, for each of its pages, `text` page id, `text` route and `text` title. For each section after the first come `varint` heading level, `text` heading id and `text` heading.

The first section of a page is its top. It covers the title, description, tags and any text before the second heading, and a result there has no heading id.

## Splitting text into words

The index and the query use the same steps, in [text.blood](src/text.blood):

1. Fold case and accents with the tables in [fold.blood](src/fold.blood): `É` becomes `e` and `ß` becomes `ss`. Full-width forms become ASCII. Combining marks and zero-width characters vanish.
2. Letters and digits form words. `_`, `-`, `.` and lower-to-upper case changes split a compound into parts, and it also yields all parts joined: `maxRetries` gives `max`, `retries` and `maxretries`. A compound of more than four parts has no joined form.
3. An apostrophe followed by a lowercase letter vanishes after three or more letters, and otherwise splits: `don't` gives `dont` and `l'image` gives `l` and `image`.
4. Chinese, Japanese, Korean, Thai, Lao, Khmer and Burmese runs give each pair of neighboring characters, and the last character alone.
5. Words over 48 bytes are dropped.

Body text also drops the words in `STOPWORDS` in [index.blood](src/index.blood).

## Searching

[query.blood](src/query.blood) is the reference. In outline:

1. **Plan.** Each query word collects up to 24 indexed words, or 8 for one or two letters: the word itself, inflections with the same stem, words it begins, and joined or split spellings. A word that isn't known in the requested scope also tries words one or two edits away, where swapping neighbors is one edit. A word in few sections of that scope also tries a neighbor at least 30 times as common there, which can take another fetch. Stopwords and single letters keep only their best match. The best match of every other word is always kept. The rest are added from the highest weight down while the total stays within 74,000, where each costs 2,500 plus its planned count. A match that doesn't fit is skipped and the next one tried. This keeps a first query small.
2. **Fetch.** Load the postings files for those words.
3. **Score.** Each section scores with BM25F, `k1` 1.2: heading counts weigh 5, body 1 and code 0.7. Of the words standing for one query word, only the best counts.
4. **Require.** A page must hold every query word if there are one or two, and three fifths of them otherwise. Stopwords and single letters are optional.
5. **Rank.** Sections add 0.35 of their page top's score, and a heading that matches the query closely adds up to 60%. A page with `n` sections that hold every query word scores `1 + 0.1 * ln(1 + min(n, 6))` times as much. A page shows at most three sections. Equal scores order by page id, then position.
6. **Fetch** the page files of the results.

A client may simplify planning and scoring. It then ranks a little differently but reads the same files.
