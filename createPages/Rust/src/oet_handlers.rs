//! Rust port of `createPages/OETHandlers.py` (deleted 2026-08-25).
//!
//! CHANGELOG:
//!     2026-10-29 Link DC glosses and unresolved Greek words to their own lexical data
//!     2026-10-31 Colour DC draft morphology only when every analysis agrees
//!     2026-11-03 Add more OET bookname spellings to `get_bbb_from_oet_book_name_core`
//!     2026-11-11 Treat OET-RV updated-measure additions as specially formatted text.
//!     2026-11-20 Table the OT book-code renames and add CEN, SHM, IYOV, SONGS, YESH, SOR,
//!                    YEHEZ, OVA, HAV, TSEF and ZEK; fix the HERO hover title and Title-case JOS
//!     2026-11-20 Make `oet_book_name` a per-book table matching the OET-RV `\h` names
//!     2026-11-20 Replace `apply_oet_tidy_renames` with the per-book `oet_tidy_bbb` table
//!                    following the OET-RV `\toc3` abbreviations
//!     2026-11-26 Let OET-LV word links include the subscript vowels (ₐ ₑ ᵢ ₒ ᵤ), Ş Ţ Ⱪ Ī Ū, and '?'
//!                    (as in 'Haʸrōᵢdaʸs', 'Şīḩōn' and 'Babulōn/(Bāⱱel?)'), which used to cut the link short
//!     2026-11-27 Expect BOS book codes (e.g., DNG, GES) in the DC word table references,
//!                    and report a wrong column count separately from a wrong reference
//!
//! The PyO3 wrappers that expose these functions to Python live in `lib.rs`
//! (they pull rows out of `state.OETRefData` and build/inspect BOS
//! `InternalBibleEntry` objects). Everything in this module is pure Rust so
//! that it can be unit tested without a Python interpreter.
//!
//! Faithfulness notes (deliberate quirks preserved from the Python code):
//! * `preprocess_oet_rv_entry` compares the full `(BBB,C,V)` tuple against the
//!   exception list using exact equality, so the 1- and 2-element literals in
//!   the original list (e.g., `('PSA','18')`) can never match a 3-tuple —
//!   they are kept here for documentation but are unreachable, exactly as in
//!   the Python original.
//! * The Hebrew strongs colourisation loop skips any strongs number outside
//!   `[-1..200]` (mirroring BOS `getSmallLeadingInt`'s range check), which
//!   means the `hebNeg`/`hebEl`/`hebYhwh` classes can never actually trigger
//!   for real Strong's numbers like '3068'. Preserved as-is.
//! * `get_bbb_from_oet_book_name_core` still returns the fallback book code
//!   even when it isn't a valid BOS book code (only the old dPrint differed).
//! * The OET-RV TEST_MODE preprocessing now leaves any word containing the
//!   missing/untranslated-verse placeholders `◘`/`◙` untouched (they can sit
//!   next to a footnote marker, e.g. `◘\f`, and must never be alpha-checked).
//! * The OET-RV TEST_MODE preprocessing no longer highlights words inside a
//!   "straight" `\add …\add*` span as unlinked. The OET-RV linker never puts a
//!   word link in plain added text (verified against every `\add` span in
//!   `OET-RV_*.ESFM`), so flagging those words only produced highlighting that
//!   no amount of manual linking could ever resolve. Spans that open with one
//!   of OET's "level 2" special formatting characters (`\add ≈…`, `\add !…`,
//!   `\add #…`, …) DO routinely carry word links, so those are still
//!   highlighted — see `ADD_SPECIAL_FORMATTING_CHARS`.
//! * `liven_esfm_word_links` is the native single-pass replacement for BOS
//!   `ESFMBible.livenESFMWordLinks` plus the old `§…§ / ►NNNN◄` decode pass.
//!   With the placeholder round-trip gone, the `«OrigWord»` column
//!   substitution, the `'{n}' in linkTemplate` assert, the §href gap==5
//!   assert, and the "We want to stop here" path no longer exist (they were
//!   only ever internal-consistency checks between the two stages), and the
//!   Berean `loadESFMWordFile`-on-demand plumbing is gone too (it only fed
//!   the discarded placeholder).

use std::sync::LazyLock;

use regex::Regex;

/// Word joiner used inside OET Hebrew glosses (makes console displays ugly).
pub const WJ: char = '\u{2060}';
/// Hebrew punctuation maqqaf -- word separator in uW quotes.
pub const MAQAF: char = '\u{05BE}';
/// Hebrew punctuation paseq.
pub const PASEQ: char = '\u{05C0}';
/// Narrow non-break space used by `tidy_bbb` inserts.
pub const NARROW_NON_BREAK_SPACE: char = '\u{202F}';

/// Note that single words might include a \sup \sup* span as in
/// 'Aʸsaias/(Yəshaˊə\sup yāh\sup*)¦21767' (handled by the SSsupP substitutions).
/// The letters are listed explicitly (rather than using \p{L}) so that OET-LV markers
/// like '˓…˒' and separators like '÷' and '=' stay outside the link.
/// '?' only occurs inside an alternative form, e.g., 'Babulōn/(Bāⱱel?)¦150444'.
/// The number group can hold several '+'-joined numbers, e.g., 'Israelis¦25551+25552',
/// where one OET-RV word translates several source words.
pub static LINKED_WORD_REGEX: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new("([-¬A-za-z0-9,'’ḨŌⱤḩⱪşţʦⱱĀĒāēéīōūəʸʼˊ/()ₐₑᵢₒᵤŞŢⱩĪŪ?]+)¦([1-9][0-9]{0,5}(?:\\+[1-9][0-9]{0,5})*)").unwrap()
});

static DC_LINKED_WORD_REGEX: LazyLock<Regex> = LazyLock::new(|| {
    // Any further '+'-joined numbers (one word translating several source words) are consumed but not linked
    Regex::new(r"([\p{L}\p{M}\p{N},'’ʼˊ/()¬-]+)¦([1-9][0-9]*)(?:\+[1-9][0-9]*)*").unwrap()
});

// DC tables use STEPBible/Robinson codes, not the NT table's positional codes.
// Match complete analyses: a compound such as "N-NSM + G2532=CONJ" is not
// evidence that the entire source word is a nominative noun.
static DC_VERB_MORPHOLOGY: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(r"^V-2?[PIFARLX][AMPEDONQX](?:[ISOM]-[123][SP]|P-[NGDAV][SP][MFN]|N)$").unwrap()
});
static DC_CASE_MORPHOLOGY: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(r"^(?:[NATRCDKIXQ]-|[PF]-[123]?|S-[123][SP])([NGDAV])[SP][MFN]?(?:-(?:P|T|L|PG|LG|C|S|N|ATT|HEB))?$").unwrap()
});

/// An agreed display category is only a draft inference from attested forms;
/// it is not a contextual parse. Missing/unknown/conflicting analyses abstain.
fn dc_morphology_colour_class(bbb: &str, morphology: &str) -> Option<&'static str> {
    // LAO is Latin. Its present table has no Latin morphology; Greek codes
    // must never be transferred to it, even if one accidentally enters a row.
    if bbb == "LAO" {
        return None;
    }
    let mut agreed = None;
    for analysis in morphology.split('|').map(str::trim) {
        let class = if DC_VERB_MORPHOLOGY.is_match(analysis) {
            "grkVrb"
        } else if analysis == "PRT-N" {
            "grkNeg"
        } else {
            let case = DC_CASE_MORPHOLOGY.captures(analysis)?;
            match &case[1] {
                "N" => "grkNom", "A" => "grkAcc", "G" => "grkGen",
                "D" => "grkDat", "V" => "grkVoc", _ => return None,
            }
        };
        if agreed.is_some_and(|previous| previous != class) {
            return None;
        }
        agreed = Some(class);
    }
    agreed
}

/// DC rows have thirteen columns, independent of the Hebrew and NT schemas.
/// Link unresolved Greek as well as English glosses, preserving their brackets.
pub fn liven_dc_word_links(
    text: &str, level: usize, bbb: &str,
    get_row: &dyn Fn(i64) -> Result<String, String>,
    colourise_word_classes: bool,
) -> Result<String, String> {
    let escape = |value: &str| value.replace('&', "&amp;").replace('<', "&lt;")
        .replace('>', "&gt;").replace('"', "&quot;");
    let mut result = String::with_capacity(text.len() * 2);
    let mut last_end = 0;
    for captures in DC_LINKED_WORD_REGEX.captures_iter(text) {
        let matched = captures.get(0).unwrap();
        let number: i64 = captures[2].parse().map_err(|e| format!("{bbb} DC word number: {e}"))?;
        let row = get_row(number).map_err(|e| format!("OET-LV {bbb} DC word {number}: {e}"))?;
        let fields: Vec<&str> = row.split('\t').collect();
        if fields.len() != 13 {
            return Err(format!("OET-LV {bbb} DC word {number}: expected a 13-column row, got {} columns in {row:?}", fields.len()));
        }
        if !fields[0].starts_with(&format!("{bbb}_")) {
            return Err(format!("OET-LV {bbb} DC word {number}: expected a {bbb}_ reference, got {:?} in {row:?}", fields[0]));
        }
        let chapter = fields[0].split_once('_').unwrap().1.split_once(':')
            .ok_or_else(|| format!("OET-LV {bbb} DC word {number}: invalid reference {}", fields[0]))?.0;
        if chapter.is_empty() || !chapter.bytes().all(|c| c.is_ascii_digit()) {
            return Err(format!("OET-LV {bbb} DC word {number}: invalid chapter {chapter:?}"));
        }
        let colour_class = if colourise_word_classes {
            dc_morphology_colour_class(bbb, fields[3])
        } else { None };
        let draft_note = if colour_class.is_some() {
            " — Draft grammatical colour: available form analyses agree; context unreviewed"
        } else { "" };
        let title = escape(&format!("{} — {} ({}){draft_note}", fields[1], fields[2], fields[3]));
        let class_attribute = colour_class.map(|class| format!(" class=\"{class}\""))
            .unwrap_or_default();
        result.push_str(&text[last_end..matched.start()]);
        result.push_str(&format!("<a title=\"{title}\" href=\"{}ref/DCWrd/{bbb}_C{chapter}.htm#W{number}\"{class_attribute}>{}</a>",
            "../".repeat(level), escape(&captures[1])));
        last_end = matched.end();
    }
    result.push_str(&text[last_end..]);
    if result.contains('¦') {
        return Err(format!("OET-LV {bbb}: unrecognised DC word link in {text:?}"));
    }
    Ok(result)
}

// ── getOETTidyBBB ───────────────────────────────────────────────────────────

/// Our name-bar abbreviations for the books that we've renamed (or respelt).
/// These follow the `\toc3` lines of the OET-RV ESFM files,
/// except for using UPPERCASE in the default (non-Title-case) form.
///
/// Columns: (BOS book code, book number (or other) prefix, UPPERCASE form, Title-case form, hover title).
/// The prefix (if any) is joined to the abbreviation by the `insert_char`.
/// Text is inserted directly into HTML, so must be HTML-escaped (e.g., `&amp;`).
const OET_BOOK_ABBREVIATIONS: &[(&str, &str, &str, &str, &str)] = &[
    // OT
    ("NUM", "", "CEN", "Cen", "Census (commonly called ‘Numbers’)"),
    ("JOS", "", "YEHO", "Yeho", "Yehoshua (which is closer to the Hebrew יְהוֹשֻׁעַ/Yəhōshūˊa)"),
    ("JDG", "", "H&amp;G", "H&amp;G", "Various Heroes and Guides (commonly called ‘Judges’)"),
    ("SA1", "1", "SHM", "Shm", SHMUEL_TITLE),
    ("SA2", "2", "SHM", "Shm", SHMUEL_TITLE),
    ("JOB", "", "IYOV", "Iyov", "Iyov (which is closer to the Hebrew אִיּוֹב/ʼIyyōⱱ)"),
    ("PSA", "", "SONGS", "Songs", "Songs (commonly called ‘Psalms’)"),
    ("ECC", "", "REFL", "Refl", "Reflections (sometimes also called Ecclesiastes, or from the Hebrew, Kohelet)"),
    ("ISA", "", "YESH", "Yesh", "Yeshayah (which is closer to the Hebrew יְשַׁעְיָה/Yəshaˊyāh)"),
    ("JER", "", "YIR", "Yir", "Yirmiyah (which is closer to the Hebrew יִרְמְיָ֖הוּ/Yirməyāhu)"),
    ("LAM", "", "SOR", "Sor", "Sorrows (commonly called ‘Lamentations’)"),
    ("EZE", "", "YEHEZ", "Yehez", "Yehezkel (which is closer to the Hebrew יְחֶזְקֵאל/Yəḩezqēʼl)"),
    ("JOL", "", "YOEL", "Yoel", "Yoel (which is closer to the Hebrew יוֹאֵ֖ל/Yōʼēl)"),
    ("OBA", "", "OVAD", "Ovad", "Ovadyah (which is closer to the Hebrew עֹבַדְיָה/ˊOⱱadyāh)"),
    ("JNA", "", "YONAH", "Yonah", "Yonah (which is closer to the Hebrew יוֹנָה/Yōnāh)"),
    ("MIC", "", "MIK", "Mik", "Mikah (which is closer to the Hebrew מִיכָה/Mīkāh)"),
    ("HAB", "", "HAV", "Hav", "Havakuk (which is closer to the Hebrew חֲבַקּוּק/Ḩₐⱱaqqūq)"),
    ("ZEP", "", "TSEF", "Tsef", "Tsefanyah (which is closer to the Hebrew צְפַנְיָה/Tsəfanyāh)"),
    ("ZEC", "", "ZEK", "Zek", "Zekaryah (which is closer to the Hebrew זְכַרְיָה/Zəkaryāh)"),
    // DC
    ("TOB", "", "TOVI", "Tovi", "Tovi (commonly called ‘Tobit’)"),
    ("JDT", "", "YDT", "Ydt", "Yehudit (commonly called ‘Judith’)"),
    ("ESG", "", "ESG", "EsG", "Ester (Greek) (commonly called ‘Greek Esther’)"),
    ("GES", "1", "ES", "Es", "1 Ezra (also called ‘1 Esdras’ or ‘Greek Esdras’)"),
    ("LES", "2", "ES", "Es", "2 Ezra (also called ‘2 Esdras’ or ‘Latin Esdras’)"),
    ("DNG", "", "DAG", "DaG", "Daniyel (Greek) (commonly called ‘Greek Daniel’)"),
    ("LJE", "L", "YIR", "Yir", "Letter of Yirmiyah (commonly called ‘Letter of Jeremiah’)"),
    // NT
    ("JHN", "", "YHN", "Yhn", YOHAN_TITLE),
    ("JAM", "", "YAK", "Yak", "Ya’akov (commonly called ‘James’)"),
    ("CO1", "1", "KOR", "Kor", KORINTHOS_TITLE),
    ("CO2", "2", "KOR", "Kor", KORINTHOS_TITLE),
    ("EPH", "", "EFE", "Efe", "Efesos (commonly called ‘Ephesians’)"),
    ("PHP", "", "FILI", "Fili", "Filippou (commonly called ‘Philippians’)"),
    ("COL", "", "KOL", "Kol", "Kolossai (commonly called ‘Colossians’)"),
    ("PHM", "", "FILEM", "Filem", "Filemon (commonly called ‘Philemon’)"),
    ("HEB", "", "IVR", "Ivr", "Ivrim (commonly called ‘Hebrews’)"),
    ("PE1", "1", "KEF", "Kef", KEFA_TITLE),
    ("PE2", "2", "KEF", "Kef", KEFA_TITLE),
    ("JN1", "1", "YN", "Yn", YOHAN_TITLE),
    ("JN2", "2", "YN", "Yn", YOHAN_TITLE),
    ("JN3", "3", "YN", "Yn", YOHAN_TITLE),
    ("JDE", "", "YEHU", "Yehu", "Yehudah (commonly called ‘Jude’)"),
];
const SHMUEL_TITLE: &str = "Shmuel (which is closer to the Hebrew שְׁמוּאֵל/Shəmūʼēl)";
const YOHAN_TITLE: &str = "Yohan (which is closer to the Greek Ἰωάννης/Yōannaʸs)";
const KORINTHOS_TITLE: &str = "Korinthos (commonly called ‘Corinthians’)";
const KEFA_TITLE: &str = "Kefa (commonly called ‘Peter’)";

/// Our customised version of `bos_books_codes::tidy_bbb` (port of `getOETTidyBBB`),
/// which uses our own abbreviations for the books in `OET_BOOK_ABBREVIATIONS`.
///
/// With `add_notes`, a renamed book gets a hover title and is followed by
/// the usual (tidied) abbreviation in brackets, e.g., `CEN (NUM)`.
/// `insert_char` must already have `None` mapped to `""` (as the
/// `bos_books_codes_py.tidy_bbb` binding does).
pub fn oet_tidy_bbb(bos_book_code: &str, title_case: bool, allow_four_chars: bool,
                    insert_char: &str, add_notes: bool) -> String {
    let tidied = bos_books_codes::tidy_bbb(bos_book_code, title_case, allow_four_chars, insert_char);
    let Some((_, prefix, upper, title, hover)) = OET_BOOK_ABBREVIATIONS.iter()
            .find(|(bbb, ..)| *bbb == bos_book_code) else {
        return if tidied == "ACTS" { "ACTs".to_string() } else { tidied.to_string() };
    };
    let ours = if title_case { title } else { upper };
    let prefix = if prefix.is_empty() { String::new() } else { format!("{prefix}{insert_char}") };
    if add_notes { format!("{prefix}<span title=\"{hover}\">{ours}</span> ({tidied})") }
    else { format!("{prefix}{ours}") }
}

// ── getOETBookName ──────────────────────────────────────────────────────────

/// Our OET-RV book names (from the `\h` lines of the OET-RV ESFM files) for the books
/// where they differ from the BibleOrgSys English name, formatted as
/// `OET name/(traditional name)` -- the parts can be split on `/` for search aliases.
/// For numbered books, the traditional name omits the number, e.g., `1 Shmuel/(Samuel)`.
const OET_BOOK_NAMES: &[(&str, &str)] = &[
    // OT
    ("NUM", "Census/(Numbers)"),
    ("JOS", "Yehoshua/(Joshua)"),
    ("JDG", "Heroes and Guides/(Judges)"),
    ("SA1", "1 Shmuel/(Samuel)"),
    ("SA2", "2 Shmuel/(Samuel)"),
    ("NEH", "Nehemyah/(Nehemiah)"),
    ("EST", "Ester/(Esther)"),
    ("JOB", "Iyov/(Job)"),
    ("PSA", "Songs/(Psalms)"),
    ("ECC", "Reflections/(Ecclesiastes)"),
    ("SNG", "Song of Songs/(Song of Solomon)"),
    ("ISA", "Yeshayah/(Isaiah)"),
    ("JER", "Yirmiyah/(Jeremiah)"),
    ("LAM", "Sorrows/(Lamentations)"),
    ("EZE", "Yehezkel/(Ezekiel)"),
    ("DAN", "Daniyel/(Daniel)"),
    ("HOS", "Hoshea/(Hosea)"),
    ("JOL", "Yoel/(Joel)"),
    ("OBA", "Ovadyah/(Obadiah)"),
    ("JNA", "Yonah/(Jonah)"),
    ("MIC", "Mikah/(Micah)"),
    ("HAB", "Havakuk/(Habakkuk)"),
    ("ZEP", "Tsefanyah/(Zephaniah)"),
    ("HAG", "Hagay/(Haggai)"),
    ("ZEC", "Zekaryah/(Zechariah)"),
    ("MAL", "Malaki/(Malachi)"),
    // NT
    ("MAT", "Matay/(Matthew)"),
    ("MRK", "Markos/(Mark)"),
    ("LUK", "Lukas/(Luke)"),
    ("JHN", "Yohan/(John)"),
    ("ROM", "Romai/(Romans)"),
    ("CO1", "1 Korinthos/(Corinthians)"),
    ("CO2", "2 Korinthos/(Corinthians)"),
    ("GAL", "Galatia/(Galatians)"),
    ("EPH", "Efesos/(Ephesians)"),
    ("PHP", "Filippou/(Philippians)"),
    ("COL", "Kolossai/(Colossians)"),
    ("TH1", "1 Thessalonikai/(Thessalonians)"),
    ("TH2", "2 Thessalonikai/(Thessalonians)"),
    ("TI1", "1 Timotheos/(Timothy)"),
    ("TI2", "2 Timotheos/(Timothy)"),
    ("TIT", "Titos/(Titus)"),
    ("PHM", "Filemon/(Philemon)"),
    ("HEB", "Ivrim/(Hebrews)"),
    ("JAM", "Ya’akov/Jacob/(James)"),
    ("PE1", "1 Kefa/(Peter)"),
    ("PE2", "2 Kefa/(Peter)"),
    ("JN1", "1 Yohan/(John)"),
    ("JN2", "2 Yohan/(John)"),
    ("JN3", "3 Yohan/(John)"),
    ("JDE", "Yehudah/(Jude)"),
    // DC
    ("TOB", "Tovi/(Tobit)"),
    ("JDT", "Yehudit/(Judith)"),
    ("ESG", "Greek Ester/(Greek Esther)"),
    ("WIS", "Wisdom of Shelomoh/(Wisdom of Solomon)"),
    ("SIR", "Sira/(Sirach)"),
    ("BAR", "Baruk/(Baruch)"),
    ("MAN", "Prayer of Menasheh/(Prayer of Manasseh)"),
    ("GES", "1 Ezra/(Esdras)"),
    ("LES", "2 Ezra/(Esdras)"),
    ("DNG", "Greek Daniyel/(Greek Daniel)"),
    ("LAO", "Laodikeia/(Laodiceans)"),
];

/// Handle our different spellings of well-known book names
/// (port of `getOETBookName`). Returns `None` when the BBB is unknown
/// (the Python code crashed on `None.replace(...)` in that case).
pub fn oet_book_name(bos_book_code: &str) -> Option<String> {
    let name = bos_books_codes::get_english_name_nr(bos_book_code)?;
    Some(OET_BOOK_NAMES.iter()
        .find(|(bbb, _)| *bbb == bos_book_code)
        .map_or(name, |(_, oet_name)| oet_name)
        .to_string())
}

// ── getBBBFromOETBookName ───────────────────────────────────────────────────

/// Result of looking up a BBB from an English/OET bookname.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum BbbLookup {
    /// Found a valid book code.
    Found(&'static str),
    /// The fallback lookup produced something, but it isn't a valid BOS book
    /// code — the Python original returned it anyway (after a dPrint).
    InvalidFallback(&'static str),
    /// Nothing found at all; the Python original returned None.
    NotFound,
}

impl BbbLookup {
    /// The book code if one was produced (even an invalid fallback).
    pub fn code(&self) -> Option<&'static str> {
        match self {
            BbbLookup::Found(code) | BbbLookup::InvalidFallback(code) => Some(code),
            BbbLookup::NotFound => None,
        }
    }
}

/// Remove spaces, narrow non-break spaces, and periods, then uppercase.
fn normalise_bookname(original_book_name: &str) -> String {
    original_book_name
        .chars()
        .filter(|&c| c != ' ' && c != NARROW_NON_BREAK_SPACE && c != '.')
        .flat_map(char::to_uppercase)
        .collect()
}

/// Port of `getBBBFromOETBookName`. Reuses the identical table from
/// `oet_books.rs`, then falls back to BibleOrgSys English-name lookups.
///
/// NOTE: unlike `oet_books::get_bbb_from_oet_book_name` (used internally by
/// `intro_links.rs`, which drops invalid fallbacks), this faithful port
/// returns invalid fallback codes too — see [`BbbLookup::InvalidFallback`].
pub fn get_bbb_from_oet_book_name_core(original_book_name: &str) -> BbbLookup {
    let uppered = normalise_bookname(original_book_name);

    if let Some(bos_book_code) = crate::oet_books::get_oet_bbb(&uppered) {
        return BbbLookup::Found(bos_book_code);
    }

    match bos_books_codes::english_name_to_bos_book_code(&uppered) {
        Some(code) if bos_books_codes::is_valid_bos_book_code(code) => BbbLookup::Found(code),
        Some(code) => BbbLookup::InvalidFallback(code),
        None => BbbLookup::NotFound,
    }
}

// ── wordpage filenames ──────────────────────────────────────────────────────

/// Approximation of Python `str.isdigit()` (empty string → False).
fn py_is_digit(s: &str) -> bool {
    !s.is_empty() && s.chars().all(|c| c.is_numeric())
}

/// Take an OT word-table row like `JNA_1:5w3<TAB>…` and make the wordpage
/// filename `JNAc1v5w3.htm`; segment/note rows become e.g. `JNAc1v5s2.htm`
/// (port of `getHebrewWordpageFilename` minus the state/table access).
pub fn hebrew_wordpage_filename_from_row(row: &str) -> Result<String, String> {
    let parts: Vec<&str> = row.splitn(4, '\t').collect();
    if parts.len() < 4 {
        return Err(format!(
            "AssertionError: not enough values to unpack in OT word-table row '{row}' (expected at least 4 tab-separated fields)"
        ));
    }
    let mut reference = parts[0].replacen('_', "c", 1).replacen(':', "v", 1).to_string();

    if !reference.contains('w') {
        let letter = if parts[1] == "seg" {
            "s"
        } else if parts[1].contains("note") {
            "n"
        } else {
            return Err(format!(
                "AssertionError: unexpected rowType '{}' in OT word-table row '{row}'",
                parts[1]
            ));
        };
        if !py_is_digit(parts[2]) {
            return Err(format!(
                "AssertionError: morpheme row number/list '{}' is not numeric in OT word-table row '{row}'",
                parts[2]
            ));
        }
        reference = format!("{reference}{letter}{}", parts[2]);
    }

    Ok(format!("{reference}.htm"))
}

/// Take an NT word-table row like `MRK_1:1w2<TAB>…` and make the wordpage
/// filename `MRKc1v1w2.htm` (port of `getGreekWordpageFilename` minus the
/// state/table access).
pub fn greek_wordpage_filename_from_row(row: &str) -> Result<String, String> {
    let first_field = row.split('\t').next().unwrap_or("");
    Ok(format!(
        "{}.htm",
        first_field.replacen('_', "c", 1).replacen(':', "v", 1)
    ))
}

// ── TEST_MODE preprocessing of OET-RV entries ───────────────────────────────

/// Words that are never wrapped in a `noLinkYet` span (verbatim from the
/// original list in `livenOETWordLinks`).
const NO_LINK_YET_SKIP_SET: &[&str] = &[
    "“", "”", "’", "+", "\\x", "\\xo", "\\xt", "\\f", "\\fr", "(Heb.", "—", "i.e.,", "≈i.e.,",
    "=", "◙", "…", "◘", "\\add", "\\+add", "“\\add", "‘\\add", "—\\add", "(\\add", "≈\\add",
    "^\\add", "→\\add", "i.e.,\\add*", "\\qs", "\\bd", "\\em", "\\+em", "\\fig", "\\it", "\\nd",
    "\\+nd", "‘\\nd", "\\wj", "“\\wj", "\\+wj", "’\\wj*", "—\\wj*", "“\\+wj", "\\z1", "\\z2",
    "\\z3", "\\z4", "\\z5", "\\z0", "\\zr",
];

/// References whose more complex spanning gets messed up when adding
/// "noLinkYet" in TEST_MODE. Compared with EXACT tuple equality against the
/// incoming `(BBB,C,V)` — so only the 3-element entries can ever match
/// (preserved verbatim from the original, including the unreachable shorter
/// entries).
const NO_LINK_YET_EXCEPTION_LIST: &[&[&str]] = &[
    &["EZR"],
    &["EZR", "5"],
    &["EZR", "5", "1"],
    &["EZR", "5", "12"],
    &["PSA"],
    &["PSA", "18"],
    &["PSA", "47"],
    &["PSA", "67"],
    &["PSA", "106"],
    &["PSA", "109"],
    &["PSA", "18", "1"],
    &["PSA", "47", "1"],
    &["PSA", "47", "4"],
    &["PSA", "67", "1"],
    &["PSA", "106", "1"],
    &["PSA", "106", "24"],
    &["PSA", "109", "1"],
    &["JER", "11"],
    &["LUK"],
    &["LUK", "11"],
    &["LUK", "16"],
    &["LUK", "17"],
    &["LUK", "18"],
    &["LUK", "22"],
    &["LUK", "24"],
    &["LUK", "11", "24"],
    &["LUK", "11", "37"],
    &["LUK", "11", "44"],
    &["LUK", "16", "1"],
    &["LUK", "16", "3"],
    &["LUK", "16", "31"],
    &["LUK", "16", "19"],
    &["LUK", "17", "7"],
    &["LUK", "18", "1"],
    &["LUK", "18", "3"],
    &["LUK", "22", "47"],
    &["LUK", "22", "51"],
    &["LUK", "24", "36"],
    &["LUK", "24", "47"],
];

const NO_LINK_YET_PREFIXES: &[&str] = &[
    "“", "‘", "(", "[", "—", "≈", "*", "@", "#", "%", "&", "<", ">", "^", "≡", "→", "?", "⇔",
];
const NO_LINK_YET_SUFFIXES: &[&str] = &[
    ",", ".", "?", "!", "”", "’", ":", ";", ")", "]", "\\add", "\\+add", "\\add*", "\\+add*",
    "\\x", "\\x*", "\\f", "\\f*", "\\bd*", "\\em*", "\\+em*", "\\it*", "\\nd*", "\\+nd*", "\\wj*",
    "\\+wj*", "\\qs", "\\qs*", "\\z1", "\\z2", "\\z3", "\\z4", "\\z5", "\\z0", "\\zr", "☺",
];

/// Exact-tuple-equality membership test (Python `refTuple not in (…)`)
/// preserving the arity quirk of the original literal list.
fn in_no_link_yet_exception_list(reference_tuple: &[&str]) -> bool {
    NO_LINK_YET_EXCEPTION_LIST.iter().any(|entry| *entry == reference_tuple)
}

/// OET-RV `\add` "level 2" special formatting characters — the first character
/// of an added text when the translator wants to say more than "this text was
/// added". These are exactly the ones `do_oet_rv_html_customisations` rewrites
/// into `addArticle`/`addTradName`/`addDirectObject`/`updatedMeasure`/… spans,
/// plus `>` which the
/// OET-RV sources also use. Text introduced by one of them routinely carries
/// word links (`\add ≈Jewish¦88463 meeting¦88463 halls¦88463\add*` and
/// `\add !(Israel¦83035)\add*` are both real lines), so words there still get
/// highlighted as unlinked. Plain `\add <words>\add*` spans never do.
const ADD_SPECIAL_FORMATTING_CHARS: &[char] =
    &['!', '#', '$', '%', '&', '*', '+', '<', '>', '?', '@', '^', '≈', '≡'];

/// An `\add` / `\+add` marker found inside a whitespace-delimited word.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum AddMarker {
    /// A plain `\add ` — added text, which the OET-RV linker never word-links.
    OpenPlain,
    /// A `\add ` whose content opens with one of `ADD_SPECIAL_FORMATTING_CHARS`.
    OpenSpecial,
    /// A `\add*` / `\+add*` closer.
    Close,
}

/// Find the `\add` / `\+add` markers in one whitespace-delimited word, in
/// source order, paired with the byte offset just past each marker.
///
/// `body_first_char` is the first character of the text following this word.
/// An opening marker is a word all by itself (`\add the sky\add*` splits into
/// `\add`, `the`, `sky\add*`), so the special-formatting character that decides
/// whether the span can hold word links belongs to the *next* word.
fn scan_add_markers(word: &str, body_first_char: Option<char>) -> Vec<(usize, AddMarker)> {
    let bytes = word.as_bytes();
    let mut found: Vec<(usize, AddMarker)> = Vec::new();
    let mut i = 0;
    while i < bytes.len() {
        if bytes[i] != b'\\' {
            i += 1;
            continue;
        }
        let mut after_marker = i + 1;
        if bytes.get(after_marker) == Some(&b'+') {
            after_marker += 1;
        }
        if bytes.get(after_marker..after_marker + 3) != Some(b"add".as_slice()) {
            i += 1;
            continue;
        }
        after_marker += 3;
        match bytes.get(after_marker) {
            // `\add*` / `\+add*` — the closer of a plain add
            Some(b'*') => {
                found.push((after_marker + 1, AddMarker::Close));
                i = after_marker + 1;
            }
            // A `\add` glued straight onto its text is deliberately not
            // tracked: the OET-RV sources only ever open an add with a marker
            // of its own (`\add ` / `\+add `, never `\add#` or `\addword`), and
            // treating an add as opened that we never see closed would silently
            // stop highlighting the rest of the verse. Leaving it untracked
            // just highlights a few words that perhaps didn't need it.
            Some(_) => i = after_marker,
            // End of the word, so the marker is followed by whitespace and any
            // special-formatting character starts the following word.
            None => {
                let special =
                    body_first_char.is_some_and(|c| ADD_SPECIAL_FORMATTING_CHARS.contains(&c));
                found.push((
                    after_marker,
                    if special {
                        AddMarker::OpenSpecial
                    } else {
                        AddMarker::OpenPlain
                    },
                ));
                i = after_marker;
            }
        }
    }
    found
}

fn apply_add_marker(add_stack: &mut Vec<bool>, marker: AddMarker) {
    match marker {
        AddMarker::OpenPlain => add_stack.push(true),
        AddMarker::OpenSpecial => add_stack.push(false),
        AddMarker::Close => {
            add_stack.pop();
        }
    }
}

/// Apply the markers of one word that end before `before_pos` and report how
/// many were applied, so the caller can apply the remainder itself. This lets
/// us decide about the word's core (which sits between the leading and
/// trailing markers) using the `\add` state that is current at that point.
/// Pass `usize::MAX` to apply every marker in the word.
fn apply_add_markers_before(
    add_stack: &mut Vec<bool>,
    markers: &[(usize, AddMarker)],
    before_pos: usize,
) -> usize {
    let mut applied = 0;
    for &(pos, marker) in markers {
        if pos >= before_pos {
            break;
        }
        apply_add_marker(add_stack, marker);
        applied += 1;
    }
    applied
}

/// Check `\add …\add*` balance like the original asserts do.
fn check_add_counts(text: &str, abbreviation: &str, bbb: &str, marker: &str) -> Result<(), String> {
    let opening_count = text.matches("\\add ").count();
    let closing_count = text.matches("\\add*").count();
    if opening_count != closing_count {
        return Err(format!(
            "Bad add open/close counts in OET {abbreviation} {bbb} {marker} line: {opening_count} != {closing_count}"
        ));
    }
    Ok(())
}

/// TEST_MODE preprocessing for one OET-RV entry: highlight words that don't
/// yet have a word link by wrapping them in `<span class="noLinkYet">…</span>`
/// (port of the first half of `livenOETWordLinks`).
///
/// Returns `Ok(Some(new_text))` when the entry changed, `Ok(None)` when it
/// should be kept as-is, or `Err(message)` for the various assertion failures
/// (the caller turns those into Python AssertionError exceptions).
pub fn preprocess_oet_rv_entry(
    marker: &str,
    original_text: &str,
    abbreviation: &str,
    ref_tuple: &[&str], // e.g. ['PSA'] or ['PSA','18','1'] -- arity matters!
) -> Result<Option<String>, String> {
    let bbb = ref_tuple[0];
    check_add_counts(original_text, abbreviation, bbb, marker)?;
    if original_text.is_empty() || marker != "v~" {
        return Ok(None);
    }
    if original_text.contains("\\nd \\nd ") {
        return Err(format!("Double nd in {abbreviation} {bbb} {marker:?} {original_text:?}"));
    }

    let mut words: Vec<String> = original_text
        .replace('—', " —")
        .split_whitespace()
        .map(String::from)
        .collect();
    let mut change_made = false;
    let mut in_note = false;
    // Enclosing `\add` spans, `true` when the span is a plain one. OET-RV
    // never nests `\add`s (peak depth is 1 in every file), but a stack means
    // an inner special-form span correctly wins over an outer plain one.
    let mut add_stack: Vec<bool> = Vec::new();

    let word_count = words.len();
    for word_ix in 0..word_count {
        let o_word = words[word_ix].clone();
        let add_markers =
            scan_add_markers(&o_word, words.get(word_ix + 1).and_then(|w| w.chars().next()));
        let mut new_word;

        // There's a cross-ref butted up to the left of a word
        // TODO: For now we'll take the easy way and just skip it
        if o_word.contains("\\x*") && !o_word.starts_with("\\x*") && !o_word.ends_with("\\x*") {
            in_note = false;
            apply_add_markers_before(&mut add_stack, &add_markers, usize::MAX);
            continue;
        }

        if o_word.contains('¦')
            || o_word.contains('◘')
            || o_word.contains('◙')
            || in_note
            || NO_LINK_YET_SKIP_SET.contains(&o_word.as_str())
        {
            // Leave it alone ('¦' is the word-link marker; '◘'/'◙' are the
            // missing/untranslated-verse placeholders, which can sit next to a
            // footnote marker like '\f' -- they must never be alpha-checked)
            new_word = o_word.clone();
            apply_add_markers_before(&mut add_stack, &add_markers, usize::MAX);
        } else if !in_no_link_yet_exception_list(ref_tuple) {
            let mut prefix = String::new();
            let mut suffix = String::new();
            let mut adj_word = o_word.clone();
            for _iteration in 0..5 {
                for potential_prefix in NO_LINK_YET_PREFIXES {
                    if adj_word.starts_with(potential_prefix) {
                        prefix.push_str(potential_prefix);
                        adj_word = adj_word[potential_prefix.len()..].to_string();
                    }
                }
                for potential_suffix in NO_LINK_YET_SUFFIXES {
                    if adj_word.ends_with(potential_suffix) {
                        suffix = format!("{potential_suffix}{suffix}");
                        adj_word.truncate(adj_word.len() - potential_suffix.len());
                    }
                    // Note: this second check can cut mid-word, exactly as
                    // the original Python code does
                    if let Some(index) = adj_word.find(potential_suffix) {
                        suffix = format!("{}{suffix}", &adj_word[index..]);
                        adj_word.truncate(index);
                    }
                }
            }
            // The word we would wrap is the core of the word, i.e. the bytes
            // between `prefix` and `suffix`, so only the markers before it have
            // happened by the time we decide; the rest come afterwards.
            let core_end = prefix.len() + adj_word.len();
            let markers_seen = apply_add_markers_before(&mut add_stack, &add_markers, core_end);
            // Words inside a plain `\add …\add*` span can never be linked (the
            // OET-RV linker never links added text), so highlighting them would
            // only ever produce a span the translator can't resolve.
            let in_plain_add = add_stack.last().copied().unwrap_or(false);
            new_word = o_word.clone();
            if !in_plain_add
                && !adj_word.is_empty()
                && !adj_word.starts_with('\\')
                && !py_is_digit(&adj_word)
            {
                let needs_alpha_check = !adj_word.contains('\'')
                    && !adj_word.contains(',')
                    && !adj_word.contains('-')
                    && !adj_word.contains('/')
                    && !adj_word.contains('(')
                    && !adj_word.chars().next().is_some_and(|c| c.is_numeric())
                    && !matches!(adj_word.as_str(), "i.e" | "e.g");
                if needs_alpha_check && !adj_word.chars().all(char::is_alphabetic) {
                    return Err(format!(
                        "{marker} entry word {word_ix} of {word_count} '{o_word}' strips to adjWord={adj_word:?} (prefix={prefix:?} suffix={suffix:?}) but is not alphabetic. Full line: {original_text:?}"
                    ));
                }
                new_word =
                    format!("{prefix}<span class=\"noLinkYet\">{adj_word}</span>{suffix}");
                change_made = true;
            }
            for &(_, marker) in &add_markers[markers_seen..] {
                apply_add_marker(&mut add_stack, marker);
            }
        } else {
            // Reference is in the exception list -- leave it alone
            new_word = o_word.clone();
            apply_add_markers_before(&mut add_stack, &add_markers, usize::MAX);
        }

        words[word_ix] = new_word;
        let updated = words[word_ix].as_str();
        if updated.ends_with("\\x") || updated.ends_with("\\f") || updated.ends_with("\\fig") {
            in_note = true;
        } else if updated.ends_with("\\x*")
            || updated.ends_with("\\f*")
            || updated.ends_with("\\fig*")
        {
            in_note = false;
        }
    }

    if change_made {
        let joined = words.join(" ").replace(" —", "—");
        check_add_counts(&joined, abbreviation, bbb, "")?;
        Ok(Some(joined))
    } else {
        Ok(None)
    }
}

// ── ESFM wordlink livening (single-pass) ─────────────────────────────────────

/// Strict version of BOS `getSmallLeadingInt` including its range check:
/// values outside `[-1..200]` are errors (so real Strong's numbers like
/// '3068' fail -- see the module-level faithfulness notes).
fn strict_small_leading_int(s: &str) -> Result<i16, ()> {
    let bytes = s.as_bytes();
    let mut end = 0;
    if bytes.is_empty() {
        return Err(());
    }
    if bytes[0] == b'-' {
        end = 1;
    }
    while end < bytes.len() && bytes[end].is_ascii_digit() {
        end += 1;
    }
    if end == 0 || (end == 1 && bytes[0] == b'-') {
        return Err(());
    }
    let value: i32 = s[..end].parse().map_err(|_| ())?;
    if !(-1..=200).contains(&value) {
        return Err(());
    }
    Ok(value as i16)
}

/// GREEK_CASE_CLASS_DICT from createParallelVersePages.py.
fn greek_case_class(character: char) -> Option<&'static str> {
    match character {
        'N' | 'n' => Some("Nom"),
        'G' | 'g' => Some("Gen"),
        'A' | 'a' => Some("Acc"),
        'D' | 'd' => Some("Dat"),
        'V' | 'v' => Some("Voc"),
        _ => None,
    }
}

/// Outcome of livening the `word¦number` links in one entry's text.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum WordlinkOutcome {
    /// At least one link was made.
    Livened {
        text: String,
        transliterations_added: usize,
        colourisations_added: usize,
    },
    /// No `word¦number` pattern was found (the caller logs a critical
    /// message and keeps the original entry unchanged).
    Nothing,
}

/// Liven the `word¦number` links in one entry's text, producing the final
/// word-page anchors directly.
///
/// This is the native OpenBibleData replacement for BOS
/// `ESFMBible.livenESFMWordLinks` (which the old `livenOETWordLinks` called
/// with `►{n}◄` / `§«OrigWord»§` placeholder templates) plus the old
/// `§…§ / ►NNNN◄` post-processing pass. By emitting the final hrefs, titles
/// and colourisation classes in a single pass, no link/title templates (or
/// word-table column names) need to be passed around and nothing needs to be
/// decoded afterwards.
///
/// For each match the anchor is built exactly as the two-stage version did —
/// `title` then `href` then (only when `colourise_word_classes`) `class`:
/// `<a title="…" href="{'../'*level}ref/{GrkWrd|HebWrd}/{filename}#Top"[ class="…"]>word</a>`.
/// The visible word inside the anchor is the original text untouched, and the
/// Greek/Hebrew titles and colourisation classes are derived from the word
/// table row exactly as before (see the colourisation notes in
/// brightenSRGNT / brightenUHB of createParallelVersePages.py).
///
/// `is_nt` picks the `GrkWrd`/`HebWrd` folder and the NT/OT row layout;
/// `get_row` fetches a word-table row by number; `nfc_normalise` should apply
/// Unicode NFC (used for the OT title). Returns `Ok(Livened{..})` when at
/// least one link was made, `Ok(Nothing)` when none could be, or
/// `Err(message)` on the same assertion failures as the Python original.
///
/// The `\sup ` / `\sup*` spanes inside a single word (e.g.
/// 'Aʸsaias/(Yəshaˊə\sup yāh\sup*)¦21767') are temporarily turned into
/// ordinary word-formation characters so the regex includes them, then
/// restored afterwards.
pub fn liven_esfm_word_links(
    original_text: &str,
    level: usize,
    is_nt: bool,
    get_row: &dyn Fn(i64) -> Result<String, String>,
    nfc_normalise: &dyn Fn(&str) -> String,
    colourise_word_classes: bool,
) -> Result<WordlinkOutcome, String> {
    // We have to temporarily make these into normal word-formation chars for
    // the regex to include them
    let mut text = original_text
        .replace("\\sup ", "SSsupP")
        .replace("\\sup*", "ESsupP");
    let dots = "../".repeat(level);

    // Build the anchors directly. Matches never overlap and an inserted
    // anchor cannot contain '¦', so scanning once and stitching the untouched
    // prefixes is equivalent to the old two-stage placeholder round-trip.
    let mut result = String::with_capacity(text.len() + 64);
    let mut last_end = 0usize;
    let mut transliterations_added = 0usize;
    let mut colourisations_added = 0usize;
    for captures in LINKED_WORD_REGEX.captures_iter(&text) {
        let word = captures.get(1).unwrap().as_str();
        let all_digits = captures.get(2).unwrap().as_str();
        let whole_match = captures.get(0).unwrap();

        result.push_str(&text[last_end..whole_match.start()]);

        // 'word¦N+M' means that one (OET-RV) word translates several source words:
        //  we link to the first one, but list them all in the title
        let mut linked_words: Vec<(String, String, Option<String>)> = Vec::with_capacity(1);
        for digits in all_digits.split('+') {
        let word_number: i64 = digits
            .parse()
            .map_err(|e| format!("AssertionError: bad word number '{digits}': {e}"))?;

        let row = get_row(word_number)?;
        let fields: Vec<&str> = row.split('\t').collect();

        // Build the row-derived title guts and (optional) colourisation class.
        // NOTE: We have almost identical colourisation code in brightenSRGNT()
        //       / brightenUHB() in createParallelVersePages.py
        let (filename, title_guts, class_name): (String, String, Option<String>) = if is_nt {
            if fields.len() < 12 {
                return Err(format!(
                    "AssertionError: NT word-table row {word_number} has {} tab-separated fields, expected 12",
                    fields.len()
                ));
            }
            let greek_word = fields[1];
            let sr_lemma = fields[2];
            let extended_strongs = fields[8];
            let role_letter = fields[9];
            let morphology = fields[10];

            let filename = greek_wordpage_filename_from_row(&row)?;

            let nt_class: Option<String> = if colourise_word_classes {
                if role_letter == "V" {
                    Some("grkVrb".to_string())
                } else if extended_strongs == "37560" {
                    // Greek 'οὐ' (ou) 'not'
                    Some("grkNeg".to_string())
                } else if morphology != "None" {
                    let fourth_char = morphology.chars().nth(4).ok_or_else(|| {
                        format!("IndexError: morphology '{morphology}' has no fifth character")
                    })?;
                    if fourth_char != '·' {
                        // (Middle dot) Two words in table have morphology of
                        // 'None' Jhn 5:27 w2
                        greek_case_class(fourth_char)
                            .map(|class| format!("grk{class}"))
                            .ok_or_else(|| {
                                format!(
                                    "KeyError: unknown Greek case character '{fourth_char}' in morphology '{morphology}'"
                                )
                            })
                            .map(Some)?
                    } else {
                        None
                    }
                } else {
                    None
                }
            } else {
                None
            };

            let transliterated_word = bible_transliterations::transliterate_greek(greek_word);
            let stripped_morphology = morphology.strip_prefix("····").unwrap_or(morphology);
            let from_part = if sr_lemma == transliterated_word {
                String::new()
            } else {
                format!(" from {sr_lemma}")
            };
            let title_guts = format!(
                "{greek_word} ({transliterated_word}, {stripped_morphology}){from_part}"
            );
            (filename, title_guts, nt_class)
        } else {
            if fields.len() < 19 {
                return Err(format!(
                    "AssertionError: OT word-table row {word_number} has {} tab-separated fields, expected 19",
                    fields.len()
                ));
            }
            //  0    1        2             3        4           5     6                7            ...
            // 'Ref	RowType	LemmaRowList	MorphemeRowList	Strongs	Morphology	Word	NoCantillations	…'
            let strongs = fields[4];
            let morphology = fields[5];
            let no_cantillations = fields[7];

            let filename = hebrew_wordpage_filename_from_row(&row)?;

            // Need to split at commas for correct transliteration
            let transliterated_word = no_cantillations
                .split(',')
                .map(|part| bible_transliterations::transliterate_hebrew(part, false))
                .collect::<Vec<String>>()
                .join(",");
            // Protect it so it's not adjusted in the title field
            let transliterated_word_for_title = transliterated_word.replace('ə', "~~SCHWA~~");
            let normalised_no_cantillations = nfc_normalise(no_cantillations);
            let title_guts = format!(
                "{normalised_no_cantillations} ({transliterated_word_for_title}, {morphology})"
            );

            let mut ot_class: Option<&'static str> = None;
            if colourise_word_classes {
                for sub_morphology in morphology.split(',') {
                    if sub_morphology.starts_with('V') {
                        ot_class = Some("hebVrb");
                        break;
                    }
                }
                for sub_strong in strongs.split(',') {
                    // Ignores suffixes like a,b,c -- but numbers > 200 raise in
                    // BOS getSmallLeadingInt and are skipped (quirk kept)
                    let Ok(sub_strong_int) = strict_small_leading_int(sub_strong) else {
                        continue;
                    };
                    if sub_strong_int == 369 || sub_strong_int == 3808 {
                        // Hebrew 'אַיִן' 'ayin' 'no', or 'לֹא' (lo) 'not'
                        ot_class = Some("hebNeg");
                        break;
                    }
                    if sub_strong_int == 430 || sub_strong_int == 410 || sub_strong_int == 433 {
                        // Hebrew 'אֱלֹהִים' 'ʼelohīm', 'אֵל' 'El'
                        ot_class = Some("hebEl");
                        break;
                    }
                    if sub_strong_int == 3068 || sub_strong_int == 3050 {
                        // Hebrew 'יְהוָה' 'Yahweh', 'יָהּ' 'Yah'
                        ot_class = Some("hebYhwh");
                        break;
                    }
                }
            }

            (filename, title_guts, ot_class.map(str::to_string))
        };
        linked_words.push((filename, title_guts, class_name));
        }
        let title_guts = linked_words.iter().map(|linked| linked.1.as_str()).collect::<Vec<&str>>().join(" + ");
        let (filename, _, class_name) = linked_words.swap_remove(0);

        let class_attr = class_name
            .as_ref()
            .map(|class| format!(" class=\"{class}\""))
            .unwrap_or_default();
        result.push_str(&format!(
            "<a title=\"{title_guts}\" href=\"{dots}ref/{}{filename}#Top\"{class_attr}>{word}</a>",
            if is_nt { "GrkWrd/" } else { "HebWrd/" },
        ));
        transliterations_added += 1;
        if class_name.is_some() {
            colourisations_added += 1;
        }
        last_end = whole_match.end();
    }
    result.push_str(&text[last_end..]);
    // Restores our 'hidden' HTML markup
    text = result.replace("SSsupP", "\\sup ").replace("ESsupP", "\\sup*");

    if transliterations_added > 0 || colourisations_added > 0 {
        Ok(WordlinkOutcome::Livened {
            text,
            transliterations_added,
            colourisations_added,
        })
    } else {
        Ok(WordlinkOutcome::Nothing)
    }
}
// ── findOLQuoteInLV core ────────────────────────────────────────────────────

/// What `findOLQuoteInLV` should do after the core matcher ran.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum OlQuoteOutcome {
    /// Assembled HTML for the LV quote.
    Html(String),
    /// Couldn't find a starting word number; caller logs an error and
    /// returns ''.
    NoStartingWord,
}

/// Pick the first non-empty gloss field: contextual word gloss,
/// contextual morpheme glosses, morpheme glosses, then no-cantillations.
fn pick_gloss<'a>(fields: &[&'a str]) -> &'a str {
    for index in [10usize, 9, 8, 7] {
        let Some(field) = fields.get(index) else { continue };
        if !field.is_empty() {
            return field;
        }
    }
    ""
}

/// Port of the matching heart of `findOLQuoteInLV`.
///
/// * `lv_texts` are the `getOriginalText()` values of the OET-LV verse
///   entries (used only to discover a starting word number).
/// * `get_row`/`table_len` give access to the relevant word table.
/// * `log` receives `(level, message)` pairs ("critical"/"error"/"warning").
///
/// Returns `Err(message)` where the Python code asserted (AssertionError).
#[allow(clippy::too_many_arguments)]
pub fn find_ol_quote_in_lv_core(
    reference: &str,
    lv_texts: &[String],
    _table_len: usize,
    get_row: &dyn Fn(i64) -> Result<String, String>,
    get_indexes: &dyn Fn(&str) -> Result<Vec<i64>, String>,
    occurrence_number: i64,
    original_language_quote: &str,
    is_nt: bool,
    log: &dyn Fn(&str, &str),
) -> Result<OlQuoteOutcome, String> {
    // Find an ESFM word number that belongs with this B/C/V
    let mut word_number_str = String::new();
    for text in lv_texts {
        if text.is_empty() || !text.contains('¦') {
            continue; // no interest to us here
        }
        if word_number_str.is_empty() {
            // We only need to find one word number (preferably the first one) here
            let chars: Vec<char> = text.chars().collect();
            let ix_marker = chars.iter().position(|&c| c == '¦').unwrap_or(0);
            for increment in 1..=6 {
                // (maximum of six word-number digits)
                let Some(&character) = chars.get(ix_marker + increment) else {
                    return Err(format!(
                        "IndexError: string index out of range reading word number after ¦ in '{text}'"
                    ));
                };
                if character.is_ascii_digit() {
                    word_number_str.push(character); // Append the next digit
                } else {
                    break;
                }
            }
        }
        if !word_number_str.is_empty() {
            // we only need one
            break;
        }
    }
    if word_number_str.is_empty() {
        return Ok(OlQuoteOutcome::NoStartingWord);
    }
    let word_numbers = get_indexes(reference)?;

    // Ok, now we can try to match the given Greek/Hebrew words
    //     Note: We don't try to match punctuation, only the clean words
    let mut adjusted_quote = original_language_quote.trim().to_string();
    for punctuation in [",", ".", "?", "!", ";", ":", "—", "(", ")"] {
        adjusted_quote = adjusted_quote.replace(punctuation, "");
    }
    // Rev 15:4 after final ? is removed above
    if adjusted_quote.ends_with(" & ") {
        adjusted_quote.truncate(adjusted_quote.len() - " & ".len());
    }
    if !is_nt {
        // We use commas to separate Hebrew morphemes instead of word joiners
        adjusted_quote = adjusted_quote.replace(WJ, ",");
        // And we separate words by maqqaf
        adjusted_quote = adjusted_quote.replace(MAQAF, " ");
        adjusted_quote = adjusted_quote.replace(PASEQ, "").replace("  ", " ");
    }
    // Cleans up and copes with uW having multiple spaces
    adjusted_quote = adjusted_quote.replace("   ", " ").replace("  ", " ").trim().to_string();

    let ol_words: Vec<&str> = adjusted_quote.split(' ').collect();
    if ol_words.contains(&"") {
        return Err(format!(
            "findOLQuoteInLV: uW UTN has unexpected empty string {reference} {ol_words:?} from '{adjusted_quote}' from '{original_language_quote}'"
        ));
    }

    let mut current_occurrence_number = occurrence_number;
    let mut ol_index = 0usize;
    let mut lv_english_words: Vec<String> = Vec::new();
    let mut in_gap = false;
    // Just for curiosity / debugging
    let mut match_start: Option<i64> = None;

    for &word_number in &word_numbers {
        let row_str = get_row(word_number)?;
        let row: Vec<String> = row_str.split('\t').map(String::from).collect();
        if !is_nt && (row.get(1).map(String::as_str) == Some("seg")
            || row.get(1).is_some_and(|rt| rt.contains("note"))) {
            continue;
        }
        let mut ol_word = ol_words[ol_index];
        if ol_word == "&" {
            lv_english_words.push("&".to_string());
            ol_index += 1;
            if ol_index == 0 {
                log(
                    "critical",
                    &format!(
                        "findOLQuoteInLV: uW UTN has ampersand at beginning {reference} '{original_language_quote}'"
                    ),
                );
            } else if ol_index == ol_words.len() {
                log(
                    "critical",
                    &format!(
                        "findOLQuoteInLV: uW UTN has ampersand at end {reference} '{original_language_quote}'"
                    ),
                );
                break; // finished
            }
            in_gap = true;
            // A gap can be empty. Try the next quoted word against this row;
            // never consume a real word merely because a separator was skipped.
            ol_word = ol_words[ol_index];
        }

        let field = |index: usize| -> Result<String, String> {
            row.get(index)
                .cloned()
                .ok_or_else(|| format!("IndexError: OT/NT word-table row {row_str:?} has no field {index}"))
        };

        if is_nt {
            // This Greek word is not in the GNT text (SR/probability column)
            if field(7)? != "X" {
                continue;
            }
            // NOTE: We have to replace MODIFIER LETTER APOSTROPHE with RIGHT
            // SINGLE QUOTATION MARK to match correctly
            if field(1)?.replace('ʼ', "’") == ol_word {
                // we have a Greek word match
                if current_occurrence_number > 0 {
                    if ol_index != 0 {
                        return Err("AssertionError: expected olIndex == 0".to_string());
                    }
                    current_occurrence_number -= 1;
                }
                if current_occurrence_number == 0 {
                    // We can start matching up now
                    lv_english_words.push(field(4)?.replace(' ', "_"));
                    in_gap = false;
                    if ol_index == 0 {
                        match_start = Some(-word_number); // negative so don't get double match below
                    }
                    ol_index += 1;
                    if ol_index >= ol_words.len() {
                        break; // finished
                    }
                }
            } else if ol_index > 0 && !in_gap {
                // No problem at all if either we haven't started yet, or else
                // we're in a gap (&)
                ol_index = 0; // We started a match and then failed -- back to the beginning
                match_start = None;
            }
        } else {
            // OT
            if field(6)? == ol_word {
                // we have a Hebrew word match
                if current_occurrence_number > 0 {
                    if ol_index != 0 {
                        return Err("AssertionError: expected olIndex == 0".to_string());
                    }
                    current_occurrence_number -= 1;
                }
                if current_occurrence_number == 0 {
                    // We can start matching up now
                    // gloss = row[10] if row[10] else row[9] if row[9]
                    //           else row[8] if row[8] else row[7]
                    if row.len() <= 10 {
                        return Err(format!(
                            "IndexError: OT word-table row has only {} fields: {row_str:?}",
                            row.len()
                        ));
                    }
                    let full_row_refs: Vec<&str> = row.iter().map(String::as_str).collect();
                    let gloss = pick_gloss(&full_row_refs);
                    if gloss.is_empty() {
                        log(
                            "critical",
                            &format!("No available gloss1 for Hebrew {row_str}"),
                        );
                    }
                    lv_english_words.push(gloss.replace(' ', "_"));
                    in_gap = false;
                    if ol_index == 0 {
                        match_start = Some(-word_number); // negative so don't get double match below
                    }
                    ol_index += 1;
                    if ol_index >= ol_words.len() {
                        break; // finished
                    }
                }
            } else if ol_index > 0 && !in_gap {
                ol_index = 0; // We started a match and then failed -- back to the beginning
                match_start = None;
            }
        }
    }

    if ol_index < ol_words.len() {
        // We didn't match them all
        let mut our_words: Vec<String> = Vec::new();
        for &probe_word_number in &word_numbers {
            let row_str = get_row(probe_word_number)?;
            let row: Vec<String> = row_str.split('\t').map(String::from).collect();
            let field = |index: usize| -> Result<String, String> {
                row.get(index)
                    .cloned()
                    .ok_or_else(|| format!("IndexError: word-table row {row_str:?} has no field {index}"))
            };
            if is_nt {
                if field(7)? != "X" {
                    // This Greek word is not in the GNT text
                    continue;
                }
                if match_start == Some(-probe_word_number) {
                    match_start = Some(our_words.len() as i64); // Convert to index of these words
                }
                our_words.push(field(1)?);
            } else {
                if match_start == Some(-probe_word_number) {
                    match_start = Some(our_words.len() as i64); // Convert to index of these words
                }
                if row.len() <= 10 {
                    return Err(format!(
                        "IndexError: OT word-table row has only {} fields: {row_str:?}",
                        row.len()
                    ));
                }
                let full_row_refs: Vec<&str> = row.iter().map(String::as_str).collect();
                let gloss = pick_gloss(&full_row_refs);
                if gloss.is_empty() {
                    log("error", &format!("No available gloss2 for Hebrew {row_str}"));
                }
                our_words.push(gloss.to_string());
            }
        }
        let link = if is_nt {
            "<a href=\"#SR-GNT\">SR-GNT</a>"
        } else {
            "<a href=\"#UHB\">UHB</a>"
        };
        lv_english_words.push(format!(
            "(Some words not found in {link}: {})",
            our_words.join(" ")
        ));
        log(
            "warning",
            &format!(
                "findOLQuoteInLV unable to match {reference} '{original_language_quote}' occurrenceNumber={occurrence_number} currentOccurrenceNumber={current_occurrence_number} inGap={in_gap}\n  olWords={ol_words:?}  olIndex={ol_index}\n  ourWords={our_words:?} matchStart={match_start:?}"
            ),
        );
    }

    let assembled_html = lv_english_words.join(" ");
    if !is_nt {
        let assembled_html = assembled_html
            // Not totally sure where/why some of these have an underline
            // after the ESFM marker where a space is expected
            .replace("\\untr_", "<span class=\"untr\">")
            .replace("\\untr ", "<span class=\"untr\">")
            .replace("\\untr*", "</span>")
            .replace("\\nd_", "<span class=\"nd\">")
            .replace("\\nd ", "<span class=\"nd\">")
            .replace("\\nd*", "</span>");
        return Ok(OlQuoteOutcome::Html(assembled_html));
    }
    Ok(OlQuoteOutcome::Html(assembled_html))
}

// ── tests ───────────────────────────────────────────────────────────────────

#[cfg(test)]
mod tests {
    use super::*;

    const IDENTITY_NFC: fn(&str) -> String = |s| s.to_string();

    // ── getOETTidyBBB ───────────────────────────────────────────────────────

    #[test]
    fn test_oet_tidy_bbb_passthrough() {
        assert_eq!(oet_tidy_bbb("GEN", false, true, "", false), "GEN");
        assert_eq!(oet_tidy_bbb("MAT", false, true, " ", true), "MAT");
        assert_eq!(oet_tidy_bbb("MRK", true, true, "", true), "Mark");
        assert_eq!(oet_tidy_bbb("KI1", false, true, "\u{202F}", true), "1\u{202F}KI");
        assert_eq!(oet_tidy_bbb("ACT", false, true, "", true), "ACTs"); // no notes variant!
        assert_eq!(oet_tidy_bbb("ACT", true, true, "", false), "Acts");
    }

    #[test]
    fn test_oet_tidy_bbb_renames() {
        assert_eq!(oet_tidy_bbb("NUM", false, true, "", false), "CEN");
        assert_eq!(oet_tidy_bbb("NUM", true, true, "", true),
            "<span title=\"Census (commonly called ‘Numbers’)\">Cen</span> (Num)");
        assert_eq!(oet_tidy_bbb("JOS", true, true, "", false), "Yeho");
        assert_eq!(oet_tidy_bbb("JDG", false, true, "", false), "H&amp;G");
        assert_eq!(oet_tidy_bbb("JNA", false, true, "", true),
            "<span title=\"Yonah (which is closer to the Hebrew יוֹנָה/Yōnāh)\">YONAH</span> (JNA)");
        assert_eq!(oet_tidy_bbb("JHN", true, true, "", false), "Yhn");
        assert_eq!(oet_tidy_bbb("JAM", false, true, "", false), "YAK");
        assert_eq!(oet_tidy_bbb("JDE", true, true, "", true),
            "<span title=\"Yehudah (commonly called ‘Jude’)\">Yehu</span> (Jude)");
        assert_eq!(oet_tidy_bbb("EZE", false, false, "", false), "YEHEZ"); // even without four chars
    }

    #[test]
    fn test_oet_tidy_bbb_numbered() {
        for insert_char in ["\u{202F}", " ", ""] {
            assert_eq!(oet_tidy_bbb("SA1", false, true, insert_char, false), format!("1{insert_char}SHM"));
            assert_eq!(oet_tidy_bbb("SA2", true, true, insert_char, true),
                format!("2{insert_char}<span title=\"{SHMUEL_TITLE}\">Shm</span> (2{insert_char}Sam)"));
            assert_eq!(oet_tidy_bbb("JN3", true, true, insert_char, false), format!("3{insert_char}Yn"));
            assert_eq!(oet_tidy_bbb("CO1", false, true, insert_char, false), format!("1{insert_char}KOR"));
            assert_eq!(oet_tidy_bbb("PE2", false, true, insert_char, true),
                format!("2{insert_char}<span title=\"{KEFA_TITLE}\">KEF</span> (2{insert_char}PET)"));
        }
    }

    #[test]
    fn test_oet_book_abbreviations_table() {
        for (i, (bbb, prefix, upper, title, hover)) in OET_BOOK_ABBREVIATIONS.iter().enumerate() {
            assert!(bos_books_codes::get_english_name_nr(bbb).is_some(), "{bbb}");
            assert!(OET_BOOK_ABBREVIATIONS[i+1..].iter().all(|(b, ..)| b != bbb), "{bbb} repeated");
            // No two books display the same
            assert!(OET_BOOK_ABBREVIATIONS[i+1..].iter().all(|(_, p, u, ..)| (p, u) != (prefix, upper)), "{bbb}");
            assert_eq!(upper.to_uppercase(), title.to_uppercase(), "{bbb}");
            assert!(!hover.is_empty() && !hover.contains('"') && !hover.contains('<'), "{bbb}");
            assert!(!upper.replace("&amp;", "").contains('&'), "{bbb} needs HTML-escaping");
        }
    }

    // ── getOETBookName ──────────────────────────────────────────────────────

    #[test]
    fn test_oet_book_name() {
        assert_eq!(oet_book_name("GEN").unwrap(), "Genesis"); // same name as BOS
        assert_eq!(oet_book_name("AMO").unwrap(), "Amos");
        assert_eq!(oet_book_name("JOB").unwrap(), "Iyov/(Job)");
        assert_eq!(oet_book_name("PSA").unwrap(), "Songs/(Psalms)");
        assert_eq!(oet_book_name("JNA").unwrap(), "Yonah/(Jonah)"); // JNA is Jonah's BOS code
        assert_eq!(oet_book_name("JAM").unwrap(), "Ya’akov/Jacob/(James)");
        assert_eq!(oet_book_name("JOS").unwrap(), "Yehoshua/(Joshua)");
        assert_eq!(oet_book_name("JDG").unwrap(), "Heroes and Guides/(Judges)");
        assert_eq!(oet_book_name("SA1").unwrap(), "1 Shmuel/(Samuel)");
        assert_eq!(oet_book_name("JN3").unwrap(), "3 Yohan/(John)");
        assert_eq!(oet_book_name("DNG").unwrap(), "Greek Daniyel/(Greek Daniel)");
        // JON is not a valid BOS code -> get_english_name_nr returns None
        assert!(oet_book_name("JON").is_none());
        assert!(oet_book_name("ZZZ").is_none());
        // Every table entry is a valid, unique BOS book code with an `OET/(traditional)` name
        for (i, (bbb, name)) in OET_BOOK_NAMES.iter().enumerate() {
            assert!(bos_books_codes::get_english_name_nr(bbb).is_some(), "{bbb}");
            assert!(OET_BOOK_NAMES[i+1..].iter().all(|(b, _)| b != bbb), "{bbb}");
            assert!(!name.starts_with(' ') && name.ends_with(')') && name.contains("/("), "{bbb}");
        }
    }

    // ── getBBBFromOETBookName ───────────────────────────────────────────────

    #[test]
    fn test_bbb_from_oet_book_name() {
        assert_eq!(get_bbb_from_oet_book_name_core("Yonah"), BbbLookup::Found("JNA"));
        assert_eq!(get_bbb_from_oet_book_name_core("YNA"), BbbLookup::Found("JNA"));
        assert_eq!(get_bbb_from_oet_book_name_core("2 Kings."), BbbLookup::Found("KI2"));
        assert_eq!(get_bbb_from_oet_book_name_core("3 Kings"), BbbLookup::Found("KI1"));
        assert_eq!(
            get_bbb_from_oet_book_name_core("1\u{202F}Peter."),
            BbbLookup::Found("PE1")
        );
        assert_eq!(get_bbb_from_oet_book_name_core("SongofSolomon"), BbbLookup::Found("SNG"));
        // Fallback into BibleOrgSys English names
        assert_eq!(get_bbb_from_oet_book_name_core("Matthew"), BbbLookup::Found("MAT"));
        assert_eq!(get_bbb_from_oet_book_name_core(""), BbbLookup::NotFound);
    }

    // ── wordpage filenames ──────────────────────────────────────────────────

    #[test]
    fn test_hebrew_wordpage_filename() {
        assert_eq!(
            hebrew_wordpage_filename_from_row("KI2_1:3w4\tword\t7\trest").unwrap(),
            "KI2c1v3w4.htm"
        );
        assert_eq!(
            hebrew_wordpage_filename_from_row("JNA_1:5\tseg\t2\trest").unwrap(),
            "JNAc1v5s2.htm"
        );
        assert_eq!(
            hebrew_wordpage_filename_from_row("JNA_2:1\tfootnote\t12\tr").unwrap(),
            "JNAc2v1n12.htm"
        );
        assert!(hebrew_wordpage_filename_from_row("JNA_1:5\tweird\t2\tr").is_err());
        assert!(hebrew_wordpage_filename_from_row("JNA_1:5\tseg\tx2\tr").is_err());
        assert!(hebrew_wordpage_filename_from_row("no_tabs_here").is_err());
    }

    #[test]
    fn test_greek_wordpage_filename() {
        assert_eq!(
            greek_wordpage_filename_from_row("MRK_1:1w2\tgreek\trest").unwrap(),
            "MRKc1v1w2.htm"
        );
        assert_eq!(greek_wordpage_filename_from_row("REV_22:21w1").unwrap(), "REVc22v21w1.htm");
    }

    // ── TEST_MODE preprocessing ─────────────────────────────────────────────

    #[test]
    fn test_preprocess_non_verse_entries_unchanged() {
        assert_eq!(preprocess_oet_rv_entry("c", "1", "OET-RV", &["GEN", "1", "1"]).unwrap(), None);
        assert_eq!(preprocess_oet_rv_entry("v~", "", "OET-RV", &["GEN", "1", "1"]).unwrap(), None);
    }

    #[test]
    fn test_preprocess_wraps_plain_words() {
        let result =
            preprocess_oet_rv_entry("v~", "hello world", "OET-RV", &["GEN", "1", "1"]).unwrap();
        assert_eq!(
            result.unwrap(),
            "<span class=\"noLinkYet\">hello</span> <span class=\"noLinkYet\">world</span>"
        );
    }

    #[test]
    fn test_preprocess_leaves_linked_and_special_words() {
        let result =
            preprocess_oet_rv_entry("v~", "hello ¦123 world", "OET-RV", &["GEN", "1", "1"]).unwrap();
        assert_eq!(
            result.unwrap(),
            "<span class=\"noLinkYet\">hello</span> ¦123 <span class=\"noLinkYet\">world</span>"
        );
        // Skip-set entries are left alone and Lord gets wrapped
        let result =
            preprocess_oet_rv_entry("v~", "\\nd Lord\\nd* i.e.", "OET-RV", &["GEN", "1", "1"])
                .unwrap();
        assert_eq!(
            result.unwrap(),
            "\\nd <span class=\"noLinkYet\">Lord</span>\\nd* <span class=\"noLinkYet\">i</span>.e."
        );
    }

    #[test]
    fn test_preprocess_strips_prefix_and_suffix() {
        let result =
            preprocess_oet_rv_entry("v~", "(Hello),", "OET-RV", &["GEN", "1", "1"]).unwrap();
        assert_eq!(
            result.unwrap(),
            "(<span class=\"noLinkYet\">Hello</span>),"
        );
    }

    #[test]
    fn test_preprocess_em_dash_round_trip() {
        let result =
            preprocess_oet_rv_entry("v~", "be—gone", "OET-RV", &["GEN", "1", "1"]).unwrap();
        assert_eq!(
            result.unwrap(),
            "<span class=\"noLinkYet\">be</span>—<span class=\"noLinkYet\">gone</span>"
        );
    }

    #[test]
    fn test_preprocess_exception_list_blocks_wrapping() {
        // Exact 3-tuple membership
        assert_eq!(
            preprocess_oet_rv_entry("v~", "hello world", "OET-RV", &["PSA", "18", "1"]).unwrap(),
            None
        );
        // And a verse NOT in the list still wraps
        assert!(
            preprocess_oet_rv_entry("v~", "hello", "OET-RV", &["PSA", "18", "2"])
                .unwrap()
                .is_some()
        );
    }

    #[test]
    fn test_preprocess_in_note_words_skipped() {
        let result = preprocess_oet_rv_entry(
            "v~",
            "\\x 1.2 refs\\x* Hello",
            "OET-RV",
            &["GEN", "1", "1"],
        )
        .unwrap();
        assert_eq!(
            result.unwrap(),
            "\\x 1.2 refs\\x* <span class=\"noLinkYet\">Hello</span>"
        );
    }

    #[test]
    fn test_preprocess_missing_verse_placeholder_skipped() {
        // The ◘/◙ (missing/untranslated-verse) placeholders must never be
        // alpha-checked or wrapped, even when adjacent to a footnote marker.
        let result = preprocess_oet_rv_entry(
            "v~",
            "Words here.◘\\f See note\\f*",
            "OET-RV",
            &["MAT", "1", "1"],
        )
        .unwrap();
        assert_eq!(
            result.unwrap(),
            "<span class=\"noLinkYet\">Words</span> here.◘\\f See note\\f*"
        );
    }

    #[test]
    fn test_preprocess_numbers_and_ie() {
        // '123' is left alone (digits never wrapped), but bare 'i.e' is NOT
        // protected -- the '.' suffix stripping cuts it down to 'i'. This
        // mangling is faithful to the original Python behaviour.
        let result = preprocess_oet_rv_entry("v~", "123 i.e", "OET-RV", &["GEN", "1", "1"]).unwrap();
        assert_eq!(
            result.unwrap(),
            "123 <span class=\"noLinkYet\">i</span>.e"
        );
    }

    #[test]
    fn test_preprocess_add_star_butted_to_prefix_asserts() {
        // The entry-level \add/\add* balance assert fires first (faithful):
        // '\add ' count 0 vs '\add*' count 1.
        let result =
            preprocess_oet_rv_entry("v~", "+\\add*", "OET-RV", &["GEN", "1", "1"]).unwrap_err();
        assert_eq!(
            result,
            "Bad add open/close counts in OET OET-RV GEN v~ line: 0 != 1"
        );
    }

    #[test]
    fn test_preprocess_cross_ref_butted_to_word() {
        // A cross-ref marker butted up against a following word IS skipped
        let result =
            preprocess_oet_rv_entry("v~", "refs\\x*Hello next", "OET-RV", &["GEN", "1", "1"])
                .unwrap();
        assert_eq!(
            result.unwrap(),
            "refs\\x*Hello <span class=\"noLinkYet\">next</span>"
        );
        // But a standalone word ending in \x* just gets wrapped normally
        let result =
            preprocess_oet_rv_entry("v~", "word\\x* next", "OET-RV", &["GEN", "1", "1"]).unwrap();
        assert_eq!(
            result.unwrap(),
            "<span class=\"noLinkYet\">word</span>\\x* <span class=\"noLinkYet\">next</span>"
        );
    }

    #[test]
    fn test_preprocess_add_count_imbalance_is_error() {
        assert!(
            preprocess_oet_rv_entry("v~", "\\add hello", "OET-RV", &["GEN", "1", "1"]).is_err()
        );
    }

    #[test]
    fn test_preprocess_plain_add_words_not_highlighted() {
        // The OET-RV linker never puts a word link inside a plain
        // `\add …\add*` span, so nothing here is fixable by manual linking.
        assert_eq!(
            preprocess_oet_rv_entry(
                "v~",
                "\\add into the sky\\add*",
                "OET-RV",
                &["ACT", "1", "2"]
            )
            .unwrap(),
            None
        );
        // The `\+add` (embedded-marker) spelling behaves the same way
        assert_eq!(
            preprocess_oet_rv_entry(
                "v~",
                "\\+add through the veil\\+add*",
                "OET-RV",
                &["ACT", "1", "2"]
            )
            .unwrap(),
            None
        );
        // Markers butted against the surrounding text
        assert_eq!(
            preprocess_oet_rv_entry(
                "v~",
                "all across \\add the provinces of\\add* Yudea",
                "OET-RV",
                &["ACT", "1", "8"]
            )
            .unwrap()
            .unwrap(),
            "<span class=\"noLinkYet\">all</span> <span class=\"noLinkYet\">across</span> \
             \\add the provinces of\\add* <span class=\"noLinkYet\">Yudea</span>"
        );
    }

    #[test]
    fn test_preprocess_add_state_closes_so_later_words_are_highlighted() {
        let result = preprocess_oet_rv_entry(
            "v~",
            "\\add plain words\\add* \\+add more plain\\+add* linked",
            "OET-RV",
            &["ACT", "1", "2"],
        )
        .unwrap();
        assert_eq!(
            result.unwrap(),
            "\\add plain words\\add* \\+add more plain\\+add* <span class=\"noLinkYet\">linked</span>"
        );
    }

    #[test]
    fn test_preprocess_special_form_add_words_still_highlighted() {
        // '≈' (reworded) and '#' (number change) adds DO get word links in the
        // OET-RV sources (e.g. OET-RV_MRK.ESFM 7:12, `\+add ≈actively
        // discouraging\+add* \+add #them\+add*`), so their words must still be
        // highlighted.
        let result = preprocess_oet_rv_entry(
            "v~",
            "\\add ≈reworded text\\add* \\add #the clouds\\add*",
            "OET-RV",
            &["MRK", "7", "12"],
        )
        .unwrap();
        assert_eq!(
            result.unwrap(),
            "\\add ≈<span class=\"noLinkYet\">reworded</span> \
             <span class=\"noLinkYet\">text</span>\\add* \
             \\add #<span class=\"noLinkYet\">the</span> \
             <span class=\"noLinkYet\">clouds</span>\\add*"
        );
    }

    #[test]
    fn test_preprocess_add_direct_object_marker_still_highlighted() {
        // `\add <` is the addDirectObject special-formatting character, so the
        // `<` is content, not part of the marker -- and this is the case that
        // produces the `<<` that character_formatting.rs has to allow for.
        let result =
            preprocess_oet_rv_entry("v~", "\\add <Adonai\\add*", "OET-RV", &["PSA", "23", "1"])
                .unwrap();
        assert_eq!(
            result.unwrap(),
            "\\add <<span class=\"noLinkYet\">Adonai</span>\\add*"
        );
    }

    #[test]
    fn test_scan_add_markers_reads_both_marker_spellings() {
        assert_eq!(scan_add_markers("\\add", Some('t')), vec![(4, AddMarker::OpenPlain)]);
        assert_eq!(scan_add_markers("\\+add", Some('t')), vec![(5, AddMarker::OpenPlain)]);
        assert_eq!(scan_add_markers("\\add", Some('≈')), vec![(4, AddMarker::OpenSpecial)]);
        // Close then open again, as in `\add*\add ` (2509 lines of OET-RV)
        assert_eq!(
            scan_add_markers("\\add*\\add", Some('t')),
            vec![(5, AddMarker::Close), (9, AddMarker::OpenPlain)]
        );
        assert_eq!(scan_add_markers("\\add*", None), vec![(5, AddMarker::Close)]);
        // A marker glued onto its text isn't tracked, so a stray one can never
        // leave an add open for the rest of the verse
        assert_eq!(scan_add_markers("\\add≈foo", Some('t')), Vec::new());
        assert_eq!(scan_add_markers("plain", None), Vec::new());
    }

    #[test]
    fn test_preprocess_non_alphabetic_word_error_has_context() {
        // A bare en-dash like OET-RV_EST.ESFM 1:19 must fail with enough
        // context (book+C/V arrive from outside, so the message carries the
        // word index, the offending word, and the full source line).
        let result = preprocess_oet_rv_entry("v~", "a – b", "OET-RV", &["EST", "1"]).unwrap_err();
        assert_eq!(
            result,
            "v~ entry word 1 of 3 '–' strips to adjWord=\"–\" (prefix=\"\" suffix=\"\") but is not alphabetic. Full line: \"a – b\""
        );
    }

// ── native single-pass ESFM wordlink livening ──────────────────────────

    #[test]
    fn dc_links_preserve_unresolved_greek_and_use_independent_rows() {
        let row = "ODE_1:1w1\tλόγος\tλόγος\tN-NSM\tword\tword\tform-lexical\tSTEPBible\t[]\tODE_1:1\tsource.xml\t\t ";
        let get_row = |number| if number == 123885 { Ok(row.to_string()) }
            else { Err(format!("unexpected row {number}")) };
        let html = liven_dc_word_links("⟦λόγος¦123885⟧ to¦123885_speak¦123885.", 2, "ODE", &get_row, true).unwrap();
        assert!(html.starts_with("⟦<a title=\"λόγος — λόγος (N-NSM) — Draft grammatical colour:"));
        assert!(html.contains("</a>⟧"));
        assert_eq!(html.matches("../../ref/DCWrd/ODE_C1.htm#W123885").count(), 3);
        assert_eq!(html.matches("class=\"grkNom\"").count(), 3);
        assert!(!html.contains('¦'));
        let plain = liven_dc_word_links("word¦123885", 2, "ODE", &get_row, false).unwrap();
        assert!(!plain.contains("class="));
        assert!(!plain.contains("Draft grammatical colour"));
        assert!(plain.contains("DCWrd/ODE_C1.htm#W123885"));
    }

    #[test]
    fn dc_links_use_bos_book_codes_and_reject_wrong_book_rows() {
        // The DC word table uses BOS book codes (e.g., DNG, not the USFM DAG)
        let get_row = |_| Ok("DNG_1:2w3\tλόγος\tλέγω\t\tword\tword\tlexical\tSource\t[]\tSUS_1:2\tsource.xml\t\t".to_string());
        let html = liven_dc_word_links("word¦1", 2, "DNG", &get_row, true).unwrap();
        assert!(html.contains("DCWrd/DNG_C1.htm#W1"));
        let error = liven_dc_word_links("word¦1", 2, "PSS", &get_row, true).unwrap_err();
        assert!(error.contains("OET-LV PSS DC word 1: expected a PSS_ reference, got \"DNG_1:2w3\""), "{error}");
        // The old USFM-style DAG reference is now rejected
        let old_row = |_| Ok("DAG_1:2w3\tλόγος\tλέγω\t\tword\tword\tlexical\tSource\t[]\tDAG_1:2\tsource.xml\t\t".to_string());
        assert!(liven_dc_word_links("word¦1", 2, "DNG", &old_row, true).is_err());
        let short_row = |_| Ok("DNG_1:2w3\tλόγος".to_string());
        let error = liven_dc_word_links("word¦1", 2, "DNG", &short_row, true).unwrap_err();
        assert!(error.contains("expected a 13-column row, got 2 columns"), "{error}");
    }

    #[test]
    fn dc_colours_require_agreement_on_category_not_every_grammatical_feature() {
        for (analyses, expected) in [
            ("N-NSM", "grkNom"), ("N-ASF", "grkAcc"),
            ("N-GPM | N-GPN", "grkGen"), ("T-DSM | T-DSN", "grkDat"),
            ("N-VSM-T", "grkVoc"), ("P-2GS", "grkGen"),
            ("S-2SASN", "grkAcc"), ("F-3DSM", "grkDat"),
            ("V-2AAI-3S | V-AAP-NSM", "grkVrb"),
            ("V-PAN", "grkVrb"), ("PRT-N", "grkNeg"),
        ] {
            assert_eq!(dc_morphology_colour_class("TOB", analyses), Some(expected), "{analyses}");
        }
        for analyses in ["", "None", "N-PRI", "A-NUI", "PREP", "ADV", "N-XYZ", "V-UNKNOWN",
            "T-ASN | T-NSN | T-VSN", "V-PAI-2P | A-NPM", "N-NSM | CONJ",
            "N-NSM | unknown", "N-NSM |", "PRT-N | PRT-I", "N-NSM + G2532=CONJ"] {
            assert_eq!(dc_morphology_colour_class("TOB", analyses), None, "{analyses}");
        }
    }

    #[test]
    fn dc_colours_cover_additional_greek_books_but_do_not_infer_latin_grammar() {
        for bbb in ["TOB", "JDT", "ESG", "WIS", "SIR", "BAR", "LJE", "S3Y", "SUS",
            "BEL", "MA1", "MA2", "MA3", "MA4", "GES", "DNG", "MAN", "PS2", "PSS", "ODE", "LAO"] {
            let get_row = |_| Ok(format!("{bbb}_1:1w1\tword\tword\tN-NSM\tword\tword\tdraft\tsource\t[]\t{bbb}_1:1\tsource\t\t"));
            let html = liven_dc_word_links("word¦1", 2, bbb, &get_row, true).unwrap();
            assert!(html.contains(&format!("DCWrd/{bbb}_C1.htm#W1")));
            assert_eq!(html.contains("class=\"grkNom\""), bbb != "LAO", "{bbb}");
        }
    }

    fn nt_row(ref_: &str, greek: &str, lemma: &str, prob: &str, strongs: &str, role: &str, morph: &str) -> String {
        // Real NT layout: 0Ref 1GreekWord 2SRLemma 3GreekLemma 4VLTGlossWords
        //   5OETGlossWords 6GlossCaps 7Probability 8StrongsExt 9Role 10Morphology 11Tags
        format!("{ref_}\t{greek}\t{lemma}\tLEMMA\tVGLOSS\tOGLOSS\tcaps\t{prob}\t{strongs}\t{role}\t{morph}\ttags")
    }

    fn ot_row(ref_: &str, word: &str, no_cants: &str) -> String {
        // Real OT layout (19 cols, confirmed from OET-LV_OT_word_table.tsv):
        //   0Ref 1RowType 2MorphemeRowList 3LemmaRowList 4Strongs 5Morphology
        //   6Word 7NoCantillations 8MorphemeGlosses 9CtxMorphemeGlosses
        //   10WordGloss 11CtxWordGloss 12Caps 13Punct 14Order 15Insert
        //   16Role 17Nesting 18Tags
        format!("{ref_}\tword\tMR\tLR\tST\tMO\t{word}\t{no_cants}\tMG\tCMG\tWG\tCWG\tcaps\tpunct\tord\tins\trole\tnest\ttags")
    }

    fn ot_seg_row(ref_: &str) -> String {
        format!("{ref_}\tseg\tMR\tLR\tST\tMO\tSEG\tNC\tMG\tCMG\tWG\tCWG\tcaps\tpunct\tord\tins\trole\tnest\ttags")
    }

    fn make_get_row(
        rows: Vec<(i64, String)>,
    ) -> impl Fn(i64) -> Result<String, String> {
        move |number: i64| {
            rows.iter()
                .find(|(n, _)| *n == number)
                .map(|(_, r)| r.clone())
                .ok_or_else(|| format!("IndexError: no word-table row {number}"))
        }
    }

    #[test]
    fn test_liven_wordlink_nt_basic() {
        // 'And¦11' becomes the anchor exactly as the old two-stage version
        // produced it (title then href then class, from the word-table row).
        let row = nt_row("MRK_1:1w1", "καὶ", "kai", "1", "24560", "C", "ABCDGfghi");
        let get_row = make_get_row(vec![(11, row)]);
        let outcome = liven_esfm_word_links("And¦11", 1, true, &get_row, &IDENTITY_NFC, true).unwrap();
        let WordlinkOutcome::Livened { text, transliterations_added, colourisations_added } = outcome
        else {
            panic!("Expected Livened, got {outcome:?}");
        };
        assert_eq!(transliterations_added, 1);
        // morphology[4] == 'G' -> grkGen; kai == kai -> no 'from'
        assert_eq!(
            text,
            "<a title=\"καὶ (kai, ABCDGfghi)\" href=\"../ref/GrkWrd/MRKc1v1w1.htm#Top\" class=\"grkGen\">And</a>"
        );
        assert_eq!(colourisations_added, 1);
    }

    #[test]
    fn test_liven_wordlink_multiple_numbers() {
        // 'Israelis¦11+12': one English word translating two source words
        //  links to the first word and lists both in the title
        let row1 = nt_row("MRK_1:1w1", "καὶ", "kai", "1", "24560", "C", "ABCDGfghi");
        let row2 = nt_row("MRK_1:1w2", "καὶ", "kai", "1", "24560", "C", "ABCDGfghi");
        let get_row = make_get_row(vec![(11, row1), (12, row2)]);
        let outcome = liven_esfm_word_links("both¦11+12, then", 1, true, &get_row, &IDENTITY_NFC, true).unwrap();
        let WordlinkOutcome::Livened { text, transliterations_added, .. } = outcome
        else {
            panic!("Expected Livened, got {outcome:?}");
        };
        assert_eq!(transliterations_added, 1);
        assert_eq!(
            text,
            "<a title=\"καὶ (kai, ABCDGfghi) + καὶ (kai, ABCDGfghi)\" href=\"../ref/GrkWrd/MRKc1v1w1.htm#Top\" class=\"grkGen\">both</a>, then"
        );
        let captures = LINKED_WORD_REGEX.captures("Israelis¦25551+25552.").unwrap();
        assert_eq!((&captures[1], &captures[2]), ("Israelis", "25551+25552"));
    }

    #[test]
    fn test_linked_word_regex_keeps_whole_transliterated_words() {
        // These letters used to cut the link short, e.g., 'Haʸrōᵢ' was left outside the link to 'daʸs'
        for (text, word) in [("Haʸrōᵢdaʸs¦23517", "Haʸrōᵢdaʸs"), ("Maḩₐnāyim¦156759", "Maḩₐnāyim"),
                             ("Tsₑrətān/(Zarethan)¦158306", "Tsₑrətān/(Zarethan)"), ("Noˊₒmī¦123805", "Noˊₒmī"),
                             ("Şīḩōn¦158394", "Şīḩōn"), ("Ţāfat¦158285", "Ţāfat"), ("Ⱪorazin¦6771", "Ⱪorazin"),
                             ("ʼĪzeⱱel/(Jezebel)¦167394", "ʼĪzeⱱel/(Jezebel)"), ("ʼŪfāz¦308868", "ʼŪfāz"),
                             ("Babulōn/(Bāⱱel?)¦150444", "Babulōn/(Bāⱱel?)")] {
            let captures = LINKED_WORD_REGEX.captures(text).unwrap();
            assert_eq!(&captures[1], word, "in {text:?}");
        }
        // OET-LV markers and separators still stay outside the link
        for (text, word) in [("˓Was¦148889", "Was"), ("And¦155591÷the¦155591", "the"), ("in¦1=days¦1", "days")] {
            let last = LINKED_WORD_REGEX.captures_iter(text).last().unwrap();
            assert_eq!(&last[1], word, "in {text:?}");
        }
    }

    #[test]
    fn test_liven_wordlink_nt_from_sr_lemma() {
        let row = nt_row("MRK_1:1w1", "καὶ", "kaí", "1", "24560", "N", "None");
        let get_row = make_get_row(vec![(11, row)]);
        let outcome = liven_esfm_word_links("And¦11", 2, true, &get_row, &IDENTITY_NFC, true).unwrap();
        let WordlinkOutcome::Livened { text, .. } = outcome else { panic!("Expected Livened") };
        assert_eq!(
            text,
            "<a title=\"καὶ (kai, None) from kaí\" href=\"../../ref/GrkWrd/MRKc1v1w1.htm#Top\">And</a>"
        );
    }

    #[test]
    fn test_liven_wordlink_nt_colour_classes() {
        for (role, strongs, morph, expected_class) in [
            ("V", "12345", "ABCDGfghi", Some("grkVrb")),
            ("N", "37560", "ABCDGfghi", Some("grkNeg")),
            ("N", "12345", "····Nomxx", Some("grkNom")), // middle-dot prefix stripped
            ("N", "12345", "None", None),
            ("N", "12345", "ABCD·fghi", None),           // middle dot at [4]
        ] {
            let row = nt_row("MRK_1:1w1", "καὶ", "kai", "1", strongs, role, morph);
            let get_row = make_get_row(vec![(11, row)]);
            let outcome =
                liven_esfm_word_links("And¦11", 1, true, &get_row, &IDENTITY_NFC, true).unwrap();
            let WordlinkOutcome::Livened { text, colourisations_added, .. } = outcome else {
                panic!("Expected Livened for {expected_class:?}");
            };
            match expected_class {
                Some(class) => {
                    assert_eq!(colourisations_added, 1, "{morph}");
                    assert!(text.contains(&format!(" class=\"{class}\"")), "{text}");
                }
                None => {
                    assert_eq!(colourisations_added, 0, "{morph}");
                    assert!(!text.contains("class=\"grk"), "{text}");
                }
            }
        }
    }

    #[test]
    fn test_liven_wordlink_two_anchors() {
        let row1 = nt_row("MRK_1:1w1", "καὶ", "kai", "1", "24560", "C", "None");
        let row2 = nt_row("MRK_1:1w2", "δὲ", "de", "1", "11610", "C", "None");
        let get_row = make_get_row(vec![(11, row1), (12, row2)]);
        let outcome = liven_esfm_word_links(
            "And¦11 but¦12",
            1, true, &get_row, &IDENTITY_NFC, true,
        ).unwrap();
        let WordlinkOutcome::Livened { text, transliterations_added, .. } = outcome else {
            panic!("Expected Livened");
        };
        assert_eq!(transliterations_added, 2);
        assert!(text.contains("(de, None)"), "{text}");
        assert!(text.contains("(kai, None)"), "{text}");
        assert!(
            text.contains(">And</a> <a title=\"δὲ (de, None)\""),
            "{text}"
        );
        assert!(text.contains(">but</a>"), "{text}");
    }

    #[test]
    fn test_liven_wordlink_no_colourise_skips_classes() {
        // With colourise_word_classes=false, no grammatical marker classes are
        // added to the anchors, but transliteration still happens.
        let row = nt_row("MRK_1:1w1", "καὶ", "kai", "1", "24560", "V", "ABCDGfghi");
        let get_row = make_get_row(vec![(11, row)]);
        let outcome =
            liven_esfm_word_links("And¦11", 1, true, &get_row, &IDENTITY_NFC, false).unwrap();
        let WordlinkOutcome::Livened { text, transliterations_added, colourisations_added } = outcome
        else {
            panic!("Expected Livened");
        };
        assert_eq!(transliterations_added, 1);
        assert_eq!(colourisations_added, 0);
        assert!(!text.contains("class=\"grk"), "{text}");
        assert_eq!(text, "<a title=\"καὶ (kai, ABCDGfghi)\" href=\"../ref/GrkWrd/MRKc1v1w1.htm#Top\">And</a>");
    }

    #[test]
    fn test_liven_wordlink_ot_basic() {
        let row = ot_row("GEN_1:1w2", "WORD", "הָאָרֶץ").replacen("\tMO\t", "\tV-qwc-3ms\t", 1);
        let get_row = make_get_row(vec![(21, row)]);
        let outcome =
            liven_esfm_word_links("earth¦21", 1, false, &get_row, &IDENTITY_NFC, true).unwrap();
        let WordlinkOutcome::Livened { text, transliterations_added, colourisations_added } = outcome
        else {
            panic!("Expected Livened");
        };
        assert_eq!(transliterations_added, 1);
        assert_eq!(colourisations_added, 1); // verb morphology
        assert!(text.starts_with("<a title=\""), "{text}");
        assert!(text.contains("../ref/HebWrd/GENc1v1w2.htm#Top"), "{text}");
        assert!(text.contains("class=\"hebVrb\""), "{text}");
    }

    #[test]
    fn test_liven_wordlink_ot_strongs_over_200_never_colours() {
        // Faithful quirk: BOS getSmallLeadingInt raises above 200, so
        // '3068' can never trigger the hebYhwh class
        for strongs in ["3068", "3808", "430", "H3068"] {
            let row = ot_row("GEN_1:1w2", "WORD", "x")
                .replacen("\tST\t", &format!("\t{strongs}\t"), 1);
            let get_row = make_get_row(vec![(21, row)]);
            let outcome =
                liven_esfm_word_links("earth¦21", 1, false, &get_row, &IDENTITY_NFC, true).unwrap();
            let WordlinkOutcome::Livened { text, colourisations_added, .. } = outcome else {
                panic!("Expected Livened");
            };
            assert_eq!(colourisations_added, 0, "{strongs}");
            assert!(!text.contains("hebNeg"), "{text}");
        }
    }

    #[test]
    fn test_liven_wordlink_ot_schwa_protection() {
        // No Hebrew characters means transliteration returns input unchanged,
        // so we can predictably test the schwa protection
        let row = ot_row("GEN_1:1w2", "WORD", "əə").replacen("\tMO\t", "\tN-x\t", 1);
        let get_row = make_get_row(vec![(21, row)]);
        let outcome =
            liven_esfm_word_links("earth¦21", 1, false, &get_row, &IDENTITY_NFC, true).unwrap();
        let WordlinkOutcome::Livened { text, .. } = outcome else { panic!() };
        assert!(text.contains("(~~SCHWA~~~~SCHWA~~, N-x)"), "{text}");
    }

    #[test]
    fn test_liven_wordlink_sup_hiding_round_trip() {
        // A single word could include a \sup \sup* span; the substitution must
        // let the regex include it and then restore the markup in the output.
        let row = nt_row("MRK_1:1w1", "καὶ", "kai", "1", "24560", "N", "None");
        let get_row = make_get_row(vec![(13, row)]);
        let outcome =
            liven_esfm_word_links("\\sup x\\sup*y¦13", 1, true, &get_row, &IDENTITY_NFC, true).unwrap();
        let WordlinkOutcome::Livened { text, .. } = outcome else { panic!("Expected Livened") };
        assert_eq!(
            text,
            "<a title=\"καὶ (kai, None)\" href=\"../ref/GrkWrd/MRKc1v1w1.htm#Top\">\\sup x\\sup*y</a>"
        );
    }

    #[test]
    fn test_liven_wordlink_nothing_when_no_match() {
        let get_row = make_get_row(vec![]);
        assert_eq!(
            liven_esfm_word_links("plain text", 1, true, &get_row, &IDENTITY_NFC, true).unwrap(),
            WordlinkOutcome::Nothing
        );
        // '0' doesn't match [1-9]… so this is also Nothing (unchanged entry)
        assert_eq!(
            liven_esfm_word_links("bad¦0 number", 1, true, &get_row, &IDENTITY_NFC, true).unwrap(),
            WordlinkOutcome::Nothing
        );
    }

    #[test]
    fn test_liven_wordlink_row_missing_is_error() {
        let get_row = make_get_row(vec![]);
        assert!(
            liven_esfm_word_links("x¦99", 1, true, &get_row, &IDENTITY_NFC, true).is_err()
        );
    }

    #[test]
    fn test_liven_wordlink_short_greek_morphology_is_error() {
        // morphology 'AB' has no fifth character -> IndexError (faithful)
        let row = nt_row("MRK_1:1w1", "καὶ", "kai", "1", "24560", "N", "AB");
        let get_row = make_get_row(vec![(11, row)]);
        let err = liven_esfm_word_links("x¦11", 1, true, &get_row, &IDENTITY_NFC, true).unwrap_err();
        assert_eq!(err, "IndexError: morphology 'AB' has no fifth character");
    }

    #[test]
    fn test_liven_wordlink_unknown_greek_case_is_error() {
        // fifth character 'X' is not a known case -> KeyError (faithful)
        let row = nt_row("MRK_1:1w1", "καὶ", "kai", "1", "24560", "N", "ABCDGfghi").replacen("ABCDGfghi", "ABCDXfghi", 1);
        let get_row = make_get_row(vec![(11, row)]);
        let err = liven_esfm_word_links("x¦11", 1, true, &get_row, &IDENTITY_NFC, true).unwrap_err();
        assert_eq!(
            err,
            "KeyError: unknown Greek case character 'X' in morphology 'ABCDXfghi'"
        );
    }
    // ── findOLQuoteInLV core ────────────────────────────────────────────────


        fn make_get_indexes(first: i64, last: i64) -> impl Fn(&str) -> Result<Vec<i64>, String> {
            move |_reference| Ok((first..=last).collect())
        }

    #[test]
    fn test_find_ol_quote_nt_simple_match() {
        let texts = vec!["v~=and¦11 says¦12".to_string()];
        let row11 = nt_row("MRK_1:1w1", "καὶ", "kai", "X", "24560", "C", "None")
            .replacen("\tVGLOSS\t", "\tand\t", 1);
        let row12 = nt_row("MRK_1:1w2", "ἀρχή", "arch", "X", "7460", "N", "None");
        let rows = [(11usize, row11), (12, row12)];
        let get_row = |n: i64| {
            rows.iter()
                .find(|(rn, _)| *rn == n as usize)
                .map(|(_, r)| r.clone())
                .ok_or_else(|| format!("no row {n}"))
        };
        let no_log = |_level: &str, _message: &str| {};
        // Trailing comma is cleaned off before matching
        let outcome = find_ol_quote_in_lv_core(
            "MRK_1:1", &texts, 20, &get_row,&make_get_indexes(11, 12), 0, "καὶ,", true, &no_log,
        )
        .unwrap();
        assert_eq!(outcome, OlQuoteOutcome::Html("and".to_string()));
    }

    #[test]
    fn test_find_ol_quote_nt_occurrence_skipping() {
        let texts = vec!["v~=and¦11 and¦12".to_string()];
        let row11 = nt_row("MRK_1:1w1", "καὶ", "kai", "X", "24560", "C", "None");
        let row12 = nt_row("MRK_1:1w2", "καὶ", "kai", "X", "25320", "C", "None");
        // Different glosses so we can tell which matched
        let row11 = row11.replacen("\tVGLOSS\t", "\tfirst\t", 1);
        let row12 = row12.replacen("\tVGLOSS\t", "\tsecond\t", 1);
        let rows = [(11usize, row11), (12, row12)];
        let get_row = |n: i64| {
            rows.iter()
                .find(|(rn, _)| *rn == n as usize)
                .map(|(_, r)| r.clone())
                .ok_or_else(|| format!("no row {n}"))
        };
        let no_log = |_level: &str, _message: &str| {};
        // Faithful quirk: the original decrements and then accepts in the
        // same iteration, so occurrenceNumber<=1 takes the FIRST match and
        // occurrenceNumber=2 is what skips to the second one.
        let outcome = find_ol_quote_in_lv_core(
            "MRK_1:1", &texts, 20, &get_row,&make_get_indexes(11, 12), 2, "καὶ", true, &no_log,
        )
        .unwrap();
        assert_eq!(outcome, OlQuoteOutcome::Html("second".to_string()));
        let outcome_first = find_ol_quote_in_lv_core(
            "MRK_1:1", &texts, 20, &get_row,&make_get_indexes(11, 12), 1, "καὶ", true, &no_log,
        )
        .unwrap();
        assert_eq!(outcome_first, OlQuoteOutcome::Html("first".to_string()));
    }

    #[test]
    fn test_find_ol_quote_ampersand_gap() {
        let texts = vec!["v~=and¦11 coming¦12 going¦13".to_string()];
        let row11 = nt_row("MRK_1:1w1", "καὶ", "kai", "X", "24560", "C", "None")
            .replacen("\tVGLOSS\t", "\tand\t", 1);
        let row12 = nt_row("MRK_1:1w2", "σάρξ", "sarx", "X", "45610", "N", "None")
            .replacen("\tVGLOSS\t", "\tflesh\t", 1);
        let row13 = nt_row("MRK_1:1w3", "ἔρχονται", "erchontai", "X", "20640", "V", "None")
            .replacen("\tVGLOSS\t", "\tcoming\t", 1);
        let rows = [(11usize, row11), (12, row12), (13, row13)];
        let get_row = |n: i64| {
            rows.iter()
                .find(|(rn, _)| *rn == n as usize)
                .map(|(_, r)| r.clone())
                .ok_or_else(|| format!("no row {n}"))
        };
        let no_log = |_level: &str, _message: &str| {};
        let outcome = find_ol_quote_in_lv_core(
            "MRK_1:1", &texts, 20, &get_row,&make_get_indexes(11, 13), 0, "καὶ & ἔρχονται.", true, &no_log,
        )
        .unwrap();
        assert_eq!(outcome, OlQuoteOutcome::Html("and & coming".to_string()));
    }

    #[test]
    fn test_find_ol_quote_unmatched_fallback() {
        let texts = vec!["v~=something¦11 else¦12".to_string()];
        let row11 = nt_row("MRK_1:1w1", "καὶ", "kai", "X", "24560", "C", "None");
        let row12 = nt_row("MRK_1:1w2", "λέγει", "legei", "X", "30040", "V", "None");
        let row13 = nt_row("MRK_1:1w3", "ἀρχή", "arch", "X", "7460", "N", "None");
        // Next verse -- this is what stops the fallback scan
        let row14 = nt_row("MRK_1:2w1", "εὐθύς", "euthus", "X", "21170", "D", "None");
        let rows = [(11usize, row11), (12, row12), (13, row13), (14, row14)];
        let get_row = |n: i64| {
            rows.iter()
                .find(|(rn, _)| *rn == n as usize)
                .map(|(_, r)| r.clone())
                .ok_or_else(|| format!("no row {n}"))
        };
        let messages: std::cell::RefCell<Vec<(String, String)>> = std::cell::RefCell::new(vec![]);
        let log = |level: &str, message: &str| {
            messages.borrow_mut().push((level.to_string(), message.to_string()));
        };
        let outcome = find_ol_quote_in_lv_core(
            "MRK_1:1", &texts, 20, &get_row,&make_get_indexes(11, 12), 0, "ζαρίᾱ", true, &log,
        )
        .unwrap();
        let OlQuoteOutcome::Html(html) = outcome else { panic!() };
        assert!(
            html.contains(
                "(Some words not found in <a href=\"#SR-GNT\">SR-GNT</a>: καὶ λέγει)"
            ),
            "{html}"
        );
        assert!(messages.borrow().iter().any(|(level, _)| level == "warning"));
        assert!(!html.contains("ἀρχή")); // Outside the selected native rows.
    }

    #[test]
    fn test_quote_across_disjoint_native_portions_keeps_row_ids() {
        let texts = vec!["first¦5 second¦9".to_string()];
        let get_row = |n: i64| match n {
            5 => Ok(ot_row("GEN_1:2w1", "one", "b").replacen("\tWG\t", "\tfirst\t", 1)),
            9 => Ok(ot_row("GEN_2:1w1", "two", "b").replacen("\tWG\t", "\tsecond\t", 1)),
            _ => Err(format!("unselected row {n}")),
        };
        let outcome = find_ol_quote_in_lv_core("GEN_1:1", &texts, 10, &get_row,
            &|_| Ok(vec![5,9]), 1, "one two", false, &|_,_| {}).unwrap();
        assert_eq!(outcome, OlQuoteOutcome::Html("first second".to_string()));
    }

    #[test]
    fn test_find_ol_quote_ot_seg_skipping() {
        let texts = vec!["v~=word¦5 stuff¦7".to_string()];
        // Match target is field 6 (Word); gloss chain prefers field 10 (WordGloss)
        let row5 = ot_row("GEN_1:1w1", "bereshit", "b")
            .replacen("\tWG\t", "\tin-the-beginning\t", 1);
        // A segment row between the two words
        let row6 = ot_seg_row("GEN_1:1");
        let row7 = ot_row("GEN_1:1w2", "barah", "b")
            .replacen("\tWG\t", "\tcreated\t", 1);
        let rows = [(5usize, row5), (6, row6), (7, row7)];
        let get_row = |n: i64| {
            rows.iter()
                .find(|(rn, _)| *rn == n as usize)
                .map(|(_, r)| r.clone())
                .ok_or_else(|| format!("no row {n}"))
        };
        let no_log = |_level: &str, _message: &str| {};
        let outcome = find_ol_quote_in_lv_core(
            "GEN_1:1", &texts, 20, &get_row,&make_get_indexes(5, 7), 0, "bereshit & barah", false, &no_log,
        )
        .unwrap();
        assert_eq!(
            outcome,
            OlQuoteOutcome::Html("in-the-beginning & created".to_string())
        );
    }

    #[test]
    fn test_find_ol_quote_no_starting_word() {
        let texts = vec!["v~nothing here".to_string()];
        let get_row = make_get_row(vec![]);
        let no_log = |_level: &str, _message: &str| {};
        let outcome = find_ol_quote_in_lv_core(
            "MRK_1:1", &texts, 20, &get_row,&make_get_indexes(11, 12), 0, "καὶ", true, &no_log,
        )
        .unwrap();
        assert_eq!(outcome, OlQuoteOutcome::NoStartingWord);
    }

    #[test]
    fn test_find_ol_quote_empty_quote_rejected() {
        let texts = vec!["v~=x¦11".to_string()];
        let get_row = make_get_row(vec![]);
        let no_log = |_level: &str, _message: &str| {};
        // A pure-punctuation quote cleans down to '' → assertion error
        assert!(find_ol_quote_in_lv_core(
            "MRK_1:1", &texts, 20, &get_row,&make_get_indexes(11, 12), 0, ";", true, &no_log,
        )
        .is_err());
    }

    #[test]
    fn test_find_ol_quote_missing_selected_row_is_error() {
        let texts = vec!["v~=x¦11".to_string()];
        // Native references may differ, but every selected row must exist.
        let row = nt_row("LUK_9:9w1", "καὶ", "kai", "X", "1", "C", "None");
        let get_row = make_get_row(vec![(11, row)]);
        let no_log = |_level: &str, _message: &str| {};
        assert!(find_ol_quote_in_lv_core(
            "MRK_1:1", &texts, 20, &get_row,&make_get_indexes(11, 12), 0, "καὶ", true, &no_log,
        )
        .is_err());
    }
}
