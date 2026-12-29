# Saved search index, version 2

`Index.save()` returns files for a static site to publish in one folder. `SearchReader` reads them, and this page describes them for clients in other languages.

A client fetches `search.bin` once, plans a query from it, then fetches the few postings and page files that query needs.

| File | Holds | Cache |
| --- | --- | --- |
| `search.bin` | Scopes, pages, every word and the file tables | Revalidate |
| `p<sum>.bin` | Postings of a run of words: up to 4 KiB, or one word with more | Forever |
| `d<sum>.bin` | Titles, routes and headings of a run of pages: up to 6 KiB, or a part of a longer page | Forever |

Every file is a gzip file with one member and nothing behind it. The name ends in `.bin` because some hosts treat `.gz` files in their own way. Serve the files as they are. Compressing them again helps nobody. All sizes on this page that count downloads are sizes of the real files.

## Names

`<sum>` is the CRC-32 of the unpacked contents as eight lowercase hexadecimal digits. The same number is in the last eight bytes of the gzip file, lowest byte first, before the length. So a client checks a file in two steps: the last eight bytes hold the number in the name, and unpacking succeeds, which proves that the contents have that number. `DecompressionStream` refuses a wrong checksum, a file cut short and extra bytes.

Some hosts and proxies unpack the files on the way. If the bytes aren't a gzip file, take them as the contents and compute the CRC-32 yourself. An unpacked `search.bin` starts with `BDSX`.

The contents of a postings or page file end with a spare byte, which readers ignore. It is 0. If another file of the same kind before it has the same sum but other contents, it counts up until the sum is new. Files with equal contents share one name and are published once. So the same pages always give the same names, and a name in one `search.bin` never means two things.

CRC-32 finds damage, not forgery. After an edit, a changed file has the name of an old one with a chance of one in four billion.

No file unpacks to more than 16 MiB (16,777,216 bytes). Stop there. A build refuses to write more.

## When the site was replaced

A name covers only the contents, so most files stay the same after an edit, and a client with an old `search.bin` rarely notices. When a file is missing, or isn't what its name says:

1. Load `search.bin` again, past every cache. If that fails, search is unavailable.
2. Keep the files that the new one names too, and drop the others.
3. Repeat the query. If a file is missing again, search is unavailable.

Do this once for each query, never in a loop. A page that a host sends with status 200 for a missing file fails the check of the name. [client.blood](src/client.blood) is the reference.

Publish new files first, then `search.bin`, and remove old files last. On a host that can't do that, a query between two steps may be unavailable, but it never mixes two builds.

## Conventions

- `u8` is a byte and `u32` is four bytes, little-endian.
- `varint` is a LEB128 number below 2^32: seven bits a byte, lowest first, with the top bit set on every byte but the last. It takes the shortest form. Refuse a longer spelling.
- `text` is a `varint` byte length and that many bytes of UTF-8.
- Checksums are CRC-32 as in gzip.
- Refuse a file on any checksum mismatch, invalid UTF-8, leftover byte, or number outside the range this page gives.

## Root file

1. The bytes `BDSX` and `0x02`, the version.
2. Scopes: `varint` count, then `text` version, `text` locale and the `varint` average length for each. A client needs the average for nothing. It is at least 1. No two are equal, and every scope has at least one page.
3. Pages, in order of page id compared as bytes. This item has three parts, one after the other: the `varint` number of pages, then for every page the `varint` index of its scope, then for every page its `varint` number of sections, at least one. Sections are numbered from zero across all pages, and there are at most 4,194,303.
4. Words: `varint` count, then the words as below, then a zero byte. The zero byte is there even when the count is zero.
5. Counts: `varint` number of entries, then the entries as below, then for every word the `varint` index of its entry. Every entry has a word.
6. Postings files: `varint` count, then for each the `varint` number of words in it, at least one, then for each its `varint` size, then for each its `u32` sum. Words fill the files in order, and the numbers add up to the number of words.
7. Page files: the same with sections in place of words.

**Sizes** count units of 64 bytes, rounded up. Those of postings and page files are at least 1 and at most 16,777,216. Sizes only steer the download limit, so nothing else depends on them. A client can't check them before it downloads the file, and must accept a wrong one. The size of the root file is not in it. A client that got it unpacked counts two fifths of the bytes it has.

**Which words share a file** is up to the writer. This one ends a file where the next word would take it over 4 KiB of postings, or from 2 KiB on where a hash of the next word says so. Page files work alike with 6 KiB, 1.5 KiB and the page id. A page with more than 6 KiB begins a new file, and is split at its headings: at 6 KiB, or from 4 KiB on where a hash of the next heading says so. No border depends on how many words or pages come before it, so a new word or page moves few of them.

**Words** ascend by bytes, are distinct, and take 1 to 48 bytes, none below 32. Each word is a mark, then the bytes that differ from the word before it. A mark of 1 to 30 means that this word shares `previous shared length + mark - 16` bytes with the word before. A mark of 31 is followed by a `u8` with the shared length itself. The shared length is at least 0 and at most the length of the word before. The first word starts from an empty word and a previous shared length of zero. A word ends where a byte below 32 follows: the next mark, or the zero byte after the last word.

**Entries** say how common a word is. Many words share one. An entry is a `u8` count step for the whole index, a `varint` size of at least one, and that many `varint` numbers, one for each scope that holds the word, ascending by scope. A number is `scope * 3 + level`. Level 0 stands for 1 to 3 sections of that scope, level 1 for 4 to 63, and level 2 for 64 or more.

**Count step** `s`, from 1 to 22, says how many sections hold a word, as a power of two: a count from `2^(s-1)` to `2^s - 1`. Exact counts come with the postings.

An entry must be possible: `2^(s-1)` is at most the number of sections, the smallest count of each level is at most the number of sections of its scope, and some count allowed by the step equals the sum of counts allowed by the levels.

## Postings and page files

Both end with the spare byte.

A **postings file** holds for each of its words the `varint` number of pages with that word, at least one, and then those pages, ascending:

- `varint` skip. The page is `previous page + 1 + skip / 2`, rounded down, where the previous page starts at -1 for each word.
- If the skip is odd, the `varint` number of sections of that page with the word follows, at least two. Otherwise there is one.
- Then each of these sections, ascending. A `varint` head comes first. The section is `previous section + 1 + head / 32`, rounded down, where the previous section starts at -1 for each page and counts from the top of the page.
- `head % 16` is the level, 1 to 15: how much the word says about this section, with the length of the section worked in. See [Levels](#levels).
- If `head / 16` is odd, the word is in the section's heading. A `u8` follows with the number of words in the heading, 0 to 15. It leaves out stopwords and single letters from `a` to `z`, so it may be zero.

The number of sections that hold the word agrees with its count step. Because sections count from the top of their page, a new heading changes only the words of that page. An edit that takes a section to another length step can change the level of every word in it. A page that is added, removed or renamed renumbers the pages behind it, which changes most postings files.

Postings take at most three bytes for each section of the site, so those of one word always unpack to less than 16 MiB.

A **page file** holds a run of sections. For each page of these it has `text` page id, `text` route and `text` title. Then for each of the sections, except the first one of the page, come `varint` heading level, `text` heading id and `text` heading. So each part of a split page repeats its id, route and title.

The first section of a page is its top, and a result there has no heading id, no heading and level 0. It covers the title, the description, the tags and, if the page starts with text or an H1, everything before the next heading. A page that starts at an H2 or deeper has a top of only title, description and tags, and that first heading is its second section.

In the top, the title counts as a heading, and so does an H1 that differs from the title. A word in the description counts twice and one in a tag four times.

## Levels

A client only reads levels. A writer works them out in whole numbers, so that the same pages give the same files everywhere. All divisions round down.

1. The length of a section is the number of words in its body, with code counted half, rounded down to one of 0, 4, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512 and 1024.
2. The average of a scope is `16 * sum of its lengths / sections`, at least 1. All binary digits after the first five become zero. One edited page therefore almost never changes it. When it does change, most postings files change.
3. A word occurs `h` times in the heading, `b` in the body and `c` in code, counted up to 3, 31 and 7. The heading has `w` words, up to 15. With `L = 4 * average + 96 * length`: `s = 61440 * h / (9 + w) + 10240 * b * average / L + 7168 * c * average / L`.
4. The level is `(30 * s + s + 1228) / (2 * (s + 1228))`, at least 1.

This is `15 * t / (t + 1.2)`, rounded to a whole number, for `t = 5 h / (0.75 + 0.25 w / 3) + (b + 0.7 c) / (0.4 + 0.6 * length / average)`. It is BM25F without the rarity of the word. [level.blood](src/level.blood) is the reference.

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

   The same pass keeps the **download** within 256,000 bytes, by the sizes in the root file. It sets aside the root file and, for each result asked for, up to ten, one of the largest page files. So up to ten results always fit. A word whose postings file doesn't fit in the rest is left out too, and spends nothing. Words in one file share it, so it counts once. The first postings file always loads.
3. **Fetch** the postings files of those words. The root file alone decides the plan, so there is no second round.
4. **Score.** A word gives a section `level / 15` times its rarity, `ln(1 + (n - d + 0.5) / (d + 0.5))`, where `d` of the `n` sections in the requested scopes hold it. Of the words standing for one query word, only the best counts. The name that a compound forms is as rare as itself, not as its parts.
5. **Require.** A page must hold every query word if there are one or two, and three fifths of them, rounded up, otherwise. Stopwords and single letters are optional.
6. **Rank.** A page top whose title holds the query words scores up to twice as much, in proportion to how many it holds. Other sections add 0.35 of their page top's score. A heading or title that says what the query says and nothing else adds 30%. A page with `n` sections that hold every query word scores `1 + 0.1 * ln(1 + min(n, 6))` times as much. A page shows at most three sections. Equal scores order by page id, then position.
7. **Fetch** the page files of the results, best result first. The list ends before the first result whose page file would take the root file, the postings files and the page files together over 256,000 bytes. The first result always stays.

An answer is **incomplete** when the download limit left out a word or a result. Say so to the reader, for example with "Showing the best matches". `SearchReader` reports it as `complete: false`. Words that only the limit of 74,000 leaves out don't count, because an index in memory leaves them out as well.

The root file, one postings file and one page file load even beyond the limit. On a generated site of 10,000 pages with 36,000 different words and 103,000 sections, the root file takes 149 KB, the postings files 6.8 MB and the page files 1.8 MB. The largest file of each kind has 56 KB and 2.4 KB, so 83 KB stay for the words of a query. `SavedSizes.usual_query` adds up what a usual query needs: the root file, the ten page files set aside, and three times the largest postings file that several words share. `blood-docs build` warns when that is over the limit, because then queries of a few ordinary words are cut short.

`SearchReader.search` therefore answers by its third call, `SEARCH_ROUNDS`: the first names every postings file, the second every page file.

A client may simplify planning and scoring. It then ranks a little differently but reads the same files.
