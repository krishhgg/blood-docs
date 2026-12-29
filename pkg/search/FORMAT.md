# Saved search index, version 1

`Index.save()` returns files for a static site to publish in one folder. `SearchReader` reads them, and this page describes them for clients in other languages.

A client fetches `search.bin` once, plans a query from it, then fetches the few postings and page files that query needs.

| File | Holds | Cache |
| --- | --- | --- |
| `search.bin` | Scopes, section lengths, every word and the file tables | Revalidate |
| `p<i>-<build>.bin` | Postings of a run of words: up to 4 KiB, or one word with more | Forever |
| `d<i>-<build>.bin` | Titles, routes and headings of 8 pages | Forever |

`<i>` counts from zero and `<build>` is the root's build number as eight lowercase hexadecimal digits. The number covers the content of every file, so a new build never reuses a name for different data. Equal documents save to equal bytes. Serve the files compressed. The sizes below hold for gzip at level 6 as zlib writes it, the common setting. Level 1 makes the root file about 20% larger and the others up to 6%, so a query near the limit then exceeds it. Brotli makes them smaller.

A new build replaces every file, so a client with an old root may ask for one that is gone. It must then drop what it has, load `search.bin` again past its cache and repeat the query, once. If a file is missing again, search is unavailable.

## Conventions

- `u8` is a byte and `u32` is four bytes, little-endian.
- `varint` is a LEB128 number below 2^32: seven bits a byte, lowest first, with the top bit set on every byte but the last. It takes the shortest form. Refuse a longer spelling.
- `text` is a `varint` byte length and that many bytes of UTF-8.
- Checksums are CRC-32 as in gzip and zlib.
- Refuse a file on any checksum mismatch, invalid UTF-8, leftover byte, or number outside the range this page gives.

## Root file

1. The bytes `BDSX` and `0x01`, the version.
2. `u32` checksum of everything after it.
3. `u32` build number.
4. `u32` size of this file.
5. Scopes: `varint` count, then `text` version and `text` locale for each. No two are equal, and every scope has at least one page.
6. Pages, in order of page id compared as bytes. This item has three parts, one after the other: the `varint` number of pages, then for every page the `varint` index of its scope, then for every page its `varint` number of sections, at least one. Sections are numbered from zero across all pages, and there are at most 4,194,303.
7. One `u8` per section, the length step of its body, 0 to 15.
8. Words: `varint` count, then the words as below, then a zero byte. The zero byte is there even when the count is zero.
9. Counts: `varint` number of entries, then the entries as below, then for every word the `varint` index of its entry. Every entry has a word.
10. Postings files: `varint` count, then for each file the `varint` number of words in it, at least one, and its `varint` size. Words fill the files in order, and the numbers add up to the number of words.
11. Page files: for each of the `ceil(pages / 8)` files its `varint` size.

**Sizes** count units of 64 bytes, after compression and rounded up. They include something to spare, because encoders differ: 0.5% and up to 128 bytes for the root file, whose size at level 6 is counted as zlib does it, and 2.5% for the others. Those of postings and page files are at least 1 and at most 16,777,216. Sizes only steer the download limit, so nothing else depends on them. A client can't check them before it downloads the file, and must accept a wrong one.

**Words** ascend by bytes, are distinct, and take 1 to 48 bytes, none below 32. Each word is a mark, then the bytes that differ from the word before it. A mark of 1 to 30 means that this word shares `previous shared length + mark - 16` bytes with the word before. A mark of 31 is followed by a `u8` with the shared length itself. The shared length is at least 0 and at most the length of the word before. The first word starts from an empty word and a previous shared length of zero. A word ends where a byte below 32 follows: the next mark, or the zero byte after the last word.

**Entries** say how common a word is. Many words share one. An entry is a `u8` count step for the whole index, a `varint` size of at least one, and that many `varint` numbers, one for each scope that holds the word, ascending by scope. A number is `scope * 3 + level`. Level 0 stands for 1 to 3 sections of that scope, level 1 for 4 to 63, and level 2 for 64 or more.

**Count step** `s`, from 1 to 22, says how many sections hold a word, as a power of two: a count from `2^(s-1)` to `2^s - 1`. Exact counts come with the postings.

An entry must be possible: `2^(s-1)` is at most the number of sections, the smallest count of each level is at most the number of sections of its scope, and some count allowed by the step equals the sum of counts allowed by the levels.

**Length steps** stand for 0, 4, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512 and 1024 words, rounded down.

## Postings and page files

Both end with a `u32` checksum of the file's name followed by the bytes before the checksum. One file therefore can't stand in for another.

A **postings file** holds, for each of its words, a `varint` number of postings, which agrees with the word's count step, and then the postings, ascending by section:

- `varint` head. The section is `previous section + 1 + head / 2`, rounded down, where the previous section starts at -1 for each word.
- If the head is even, the word occurs once in the body.
- If the head is odd, a `varint` from 1 to 1023 follows with `heading * 256 + body * 8 + code`, the capped number of times the word occurs in each field: up to 3, 31 and 7. If `heading` isn't zero, a `u8` follows with the number of words in the section's heading, capped at 15. It leaves out stopwords and single letters from `a` to `z`, so it may be zero.

A **page file** holds, for each of its pages, `text` page id, `text` route and `text` title. For each section after the first come `varint` heading level, `text` heading id and `text` heading.

The first section of a page is its top, and a result there has no heading id, no heading and level 0. It covers the title, the description, the tags and, if the page starts with text or an H1, everything before the next heading. A page that starts at an H2 or deeper has a top of only title, description and tags, and that first heading is its second section.

In the top, the title counts as a heading, and so does an H1 that differs from the title. A word in the description counts twice and one in a tag four times.

## Splitting text into words

The index and the query use the same steps, in [text.blood](src/text.blood):

1. Fold case and accents with the tables in [fold.blood](src/fold.blood): `É` becomes `e` and `ß` becomes `ss`. Full-width forms become ASCII. Combining marks and zero-width characters vanish. Kana with a separate voicing mark and Korean syllables in separate parts join into one character each.
2. Letters and digits form words, and `_`, `-` and `.` between two of them split a compound into parts. So does a change from an ASCII lowercase to an ASCII uppercase letter, and the last capital before an ASCII lowercase letter: `HTTPServer` gives `http` and `server`. A lone `s` after capitals stays: `APIs` is one word. A letter with an accent has no case here, whether the accent is part of the character or a mark after it.
3. A compound also yields all its parts joined: `maxRetries` gives `max`, `retries` and `maxretries`. One of more than four parts has no joined form.
4. An apostrophe, `'` or `’`, vanishes when the word before it, or the part of a compound, has at least three characters and a letter follows. Otherwise it splits: `don't` gives `dont`, and `l'image` gives `l` and `image`. Case and accents make no difference.
5. Hebrew points vanish, and maqaf, paseq, sof pasuq and nun hafukha separate words.
6. Chinese, Japanese, Korean, Thai, Lao, Khmer and Burmese runs give each pair of neighboring characters, and the last character alone.
7. Words over 48 bytes are dropped.

Body text also drops the words in `STOPWORDS` in [index.blood](src/index.blood).

## Searching

[query.blood](src/query.blood) is the reference. In outline:

1. **Plan.** Each query word collects up to 24 indexed words that occur in the requested scope, or 8 for one or two letters: the word itself, inflections with the same stem, words it begins, and joined or split spellings. An unknown word also tries words one or two edits away, where swapping neighbors is one edit. So does a known word at one edit, if the levels of its matches add up to fewer than 4 sections and the neighbor's to at least 64. Here a level counts as its smallest number, 1, 4 or 64, and levels add up over the scopes that the query accepts. At most eight words of a query are corrected. A query has at most 24 words. If it has more, stopwords and single letters go first.
2. **Limit the words.** An indexed word costs `2500 + 1.5 * 2^(s-1)`, rounded down, and a query may spend 74,000. The best match of each query word comes first, cheapest first, then that of stopwords and single letters, then all others from the highest weight down. What doesn't fit is left out and the next one tried, but the first one always stays. A query word whose best match is left out no longer counts. Stopwords and single letters keep only their best match.

   The same pass keeps the **download** within 256,000 bytes, by the sizes in the root file. It sets aside the root file and, the size of the largest page file for each result asked for, up to ten and up to the number of page files. A word whose postings file doesn't fit in the rest is left out too, and spends nothing. Words in one file share it, so it counts once. The first postings file always loads.
3. **Fetch** the postings files of those words. The root file alone decides the plan, so there is no second round.
4. **Score.** Each section scores with BM25F, `k1` 1.2: heading counts weigh 5, body 1 and code 0.7. Of the words standing for one query word, only the best counts. The name that a compound forms is as rare as itself, not as its parts.
5. **Require.** A page must hold every query word if there are one or two, and three fifths of them, rounded up, otherwise. Stopwords and single letters are optional.
6. **Rank.** A page top whose title holds the query words scores up to twice as much, in proportion to how many it holds. Other sections add 0.35 of their page top's score. A heading or title that says what the query says and nothing else adds 30%. A page with `n` sections that hold every query word scores `1 + 0.1 * ln(1 + min(n, 6))` times as much. A page shows at most three sections. Equal scores order by page id, then position.
7. **Fetch** the page files of the results, best result first. The list ends before the first result whose page file would take the root file, the postings files and the page files together over 256,000 bytes. The first result always stays.

An answer is **incomplete** when the download limit left out a word or a result. Say so to the reader, for example with "Showing the best matches". `SearchReader` reports it as `complete: false`. Words that only the limit of 74,000 leaves out don't count, because an index in memory leaves them out as well.

The root file, one postings file and one page file load even beyond the limit. The root file takes about 2.4 bytes a word and 0.4 a section, so it reaches the limit alone at about 90,000 different words on 10,000 pages. Close to that, most answers are incomplete. `Index.save` returns the size of the root file as `sizes.root`, so that a build can warn.

`SearchReader.search` therefore answers by its third call, `SEARCH_ROUNDS`: the first names every postings file, the second every page file.

A client may simplify planning and scoring. It then ranks a little differently but reads the same files.
