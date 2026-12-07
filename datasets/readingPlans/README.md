# Open Bible Data (OBD)
# Reading Plans Datasets

## Introduction

These are four 365-day Bible reading plans. Most reading plans are based on chapters,
but these are based on the **sections of the Open English Translation Readers' Version (OET-RV)**.
That means that, wherever possible, each day's reading starts at the beginning of an OET-RV section
(i.e., at a section heading), and we never stop in the middle of a sentence.

| File | Books | Readings each day |
|---|---|---|
| `traditionalPlan.tsv` | The 66 books | OT, NT, Psalms, and Proverbs |
| `chronologicalPlan.tsv` | The 66 books | One or more readings in rough chronological order |
| `traditionalExplorerPlan.tsv` | The 66 books plus the deuterocanonical (DC) books including Laodiceans | OT (+DC), NT (+LAO), Psalms (+Ps 151), and Proverbs |
| `chronologicalExplorerPlan.tsv` | The 66 books plus the DC books including Laodiceans | One or more readings in rough chronological order |

The explorer plans are similar to the first two but include the extra books,
so the daily readings are longer (about 20% more words).

NOTE: Like the OET itself, these datasets are still in development.

## File format

Each plan is a UTF-8 TSV file with one line for each reading (so most days have several lines):

| Column | Meaning |
|---|---|
| `Day` | 1–365 |
| `Reading` | `OT`, `NT`, `Psalms` or `Proverbs` for the traditional plans; `1`, `2`, `3`… (the order to read them in) for the chronological plans |
| `Reference` | A continuous passage using [BibleOrgSys](https://github.com/Freely-Given-org/BibleOrgSys) book codes, e.g., `GEN_1:1-2:3`, `PSA_23:1-6`, `PRO_1:8-9` |
| `Verses` | The number of verses in the passage (verse ranges like ‘5-7’ in the OET-RV count as one) |
| `Words` | The approximate number of OET-RV words (not including footnotes or headings), as a guide to reading time |
| `Sections` | The OET-RV section headings in the passage, separated by ` / `, with ‘(part)’ after any section that's not read completely |

A day's reading in the traditional plans might occasionally have two OT (or NT) lines
when the reading goes from the end of one book into the next.

## The traditional plans

Each day has:

- **OT**: Genesis to Malachi in the usual English order, except for Psalms and Proverbs.
  The explorer plan then continues with Tobit, Judith, the Greek additions to Esther, Wisdom, Sirach,
  Baruch, 1–4 Maccabees, the Prayer of Manasseh, 1 Esdras (the part that's not in Ezra–Nehemiah), 2 Esdras,
  and the Greek additions to Daniel (in the same order as the OET).
- **NT**: Matthew to Revelation (the explorer plan has Laodiceans after Colossians).
- **Psalms**: All 150 psalms (plus Psalm 151 in the explorer plan). Short psalms are read whole,
  sometimes two at once; longer psalms are divided at OET-RV section headings or stanza breaks.
- **Proverbs**: A few sentences (about two or three verses) each day, always ending at the end of a sentence.

## The chronological plans

Day 1 is the creation account in Genesis 1:1–2:3 plus the true light that was there in the beginning
in John 1:1-18. The plans then go through the books in **rough** chronological order,
e.g., Job after Genesis 11, prophets alongside the kings that they spoke to,
psalms placed with the events in their titles (e.g., Psalm 51 after Natan confronts David),
and Paul's letters placed in the story in Acts.
Some days have only one reading; others have portions from two or more books.

The aim is to help readers follow the big story, not to give a scholarly chronology,
so many placements are only approximate (or traditional).

**Duplicated text is dropped** rather than reading the same thing twice in a row:

- Where Chronicles parallels Samuel and Kings, we normally read Samuel/Kings,
  but read the Chronicles account instead when it's noticeably fuller
  (e.g., Aviyah, Asa, Yehoshafat, Yoash, Uziyah), and keep the parts only in Chronicles
  (e.g., David's temple preparations, Hizkiyah's Passover, Menasheh's repentance).
- Other parallels like Isaiah 36–39 / 2 Kings 18–20, Jeremiah 52 / 2 Kings 24–25,
  Nehemiah 7 / Ezra 2, Psalm 18 / 2 Samuel 22, and Psalms 53, 70 and 108 (which repeat other psalms) are dropped.
- **The gospels are interleaved as a harmony.** Where accounts parallel each other,
  we keep the fullest (or most vivid) one, and drop the others if they're mostly the same content
  (despite wording differences). But a parallel account is kept (sometimes just part of it)
  if it mentions a different character or event, e.g., Luke's account of the healed ear at the arrest,
  or Herodes' questioning of Yeshua.

Every dropped passage is listed (with the reason) in `chronologicalOrder.tsv`.

In the explorer plan, the extra books are placed into the story, e.g., Psalm 151 after David defeats Galyat,
Tobit after the fall of Shomron, the Prayer of Manasseh within 2 Chronicles 33,
the Greek additions within Esther and Daniel, Baruch after Lamentations,
and 3 Maccabees, Sirach, 1, 2 and 4 Maccabees and Wisdom between Malachi and the gospels.

## The Greek forms of Esther, Daniel, and Ezra (1 Esdras)

The OET-RV Greek Esther (ESG), Greek Daniel (DNG) and 1 Esdras (GES) are complete books
which mostly repeat Esther, Daniel, and parts of Chronicles, Ezra and Nehemiah.
So both explorer plans only read the parts that aren't found elsewhere:

- Greek Esther: additions A to F (ESG 1:1; 3:13; 4:18-47; 5:1-2; 8:13; 10:4-14)
- Greek Daniel: the prayer of Azaryah and the song of the three (DNG 3:24-90), Susanna (DNG 13), and Bel and the dragon (DNG 14)
- 1 Esdras: the debate of the three guards and Zorobabel's return (GES 3:1–5:6)

The omitted passages are listed in `explorerDCOmissions.tsv`.

## How the plans are made

The plans are created by `createReadingPlans.py` from the OET-RV ESFM source files
(expected at `../../../OpenEnglishTranslation--OET/translatedTexts/ReadersVersion/`),
which are read by `oetRVSource.py` (no other Python packages are needed).

Each reading is divided into 365 days by dynamic programming which balances the number of words read each day
against the quality of the place where each day stops:
the start of a book or an OET-RV section (best), a paragraph or stanza break, or just a sentence end.
We never stop where the next verse continues the sentence.
Some sentence ends in the OET-RV source look like punctuation problems (e.g., a full stop followed by a lower-case letter):
we don't stop there either, and `uv run oetRVSource.py --punctuation GEN EXO …` lists them for checking.

To change the chronological order (or which duplicate passages are dropped),
edit `chronologicalOrder.tsv` (its header comments explain the format).
Every verse must be either read exactly once or dropped exactly once,
and the script refuses to write a plan if that's not the case.

To recreate the plans and then check them:

```bash
cd datasets/readingPlans
uv run createReadingPlans.py
uv run test_createReadingPlans.py -v
```

Because the plans depend on the OET-RV section headings and punctuation,
the generated files will change slightly as the OET-RV text is revised.

## Licence

Both the generated datasets and the source code are marked with
[CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/).
