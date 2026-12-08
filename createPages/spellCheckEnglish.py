#!/usr/bin/env -S uv run
# -\*- coding: utf-8 -\*-
# SPDX-FileCopyrightText: © 2023 Robert Hunt <Freely.Given.org+OBD@gmail.com>
# SPDX-License-Identifier: CC0-1.0
#
# spellCheckEnglish.py
#
# Script to spell check either the OET-RV or OET-LV.
#
# Copyright (C) 2023-2026 Robert Hunt
# Author: Robert Hunt <Freely.Given.org+OBD@gmail.com>
# This source code is marked with CC0 1.0 Universal.
#    To view a copy of this license, visit http://creativecommons.org

"""
Script to spell check English Bible verses.

CHANGELOG:
    2024-03-13 Added check for duplicated words
    2025-03-10 Added support for a few more internal USFM markers
    2025-04-16 Added support for removing some technical English words, but which aren't used in Bibles and so should be spelling errors
    2025-09-26 Handle MSB
    2025-10-10 Added support for (OET) LV & RV names tables
    2026-04-08 Handle divide by zero (TOTAL_GERMAN_WORDS_CHECKED_COUNT)
    2026-06-11 Handle new % (changed person) \\add format
    2026-08-24 Added collectSpellCheckResults and mergeSpellCheckResults so that results collected by forked multiprocessing children can be merged back into the parent
    2026-08-25 Added the six missing 'unsure' addPersonChange/addNegated/etc. span replacements (html.py had been emitting them with title attributes since 2026-08-22)
    2026-08-27 Truncate spelling error messages if they're too long
    2026-09-11 Tolerate dictionary entries that are missing their '\\lg ' language line (skip them with a warning) and handle running from a different folder
    2026-09-25 Handle tradName fields
    2026-10-11 Handle addOwner span in OET-LV
    2026-10-17 Recognise reviewed names and specialist vocabulary in Luther and Vulgate translations
    2026-10-18 Recognise suretyship and whoremongers from modernised older English Bibles
    2026-10-20 Check repeated words before discarding meaningful punctuation and gloss separators
    2026-10-20 Report spelling errors separately from possible repetitions in all three languages
    2026-10-21 Check marked -ies plurals such as furi(es) against their full plural forms
    2026-10-23 Accept combined OET formatting titles and LV addition descriptions
    2026-10-26 Check LSV all-capitals words and possessives against normal dictionary forms
    2026-10-29 Accept TraditionalName, GrkName, and RVName from the updated OET-RV names table
    2026-11-09 Exclude intact URLs and Hebrew/Greek words from English spelling checks; load slash-separated name alternatives and preserve known hyphenated words
    2026-11-09 Avoid duplicate entries and enforce the spelling summary display limit
    2026-11-09 Recognise inline verse references such as v7 without a hardcoded verse-number list
    2026-11-12 Accept KJB-1611 names, apostrophe-free possessives, and historical spellings
    2026-11-12 Check hyphenated compounds as whole words instead of splitting them at hyphens
    2026-11-12 Accept title-case forms of known compounds, and add per-version odd compound forms
    2026-11-13 Accept ClVg/KJB-1611 J→Y respelt names and ClVg Roman numerals; add reviewed Luth/ClVg names
    2026-11-19 Still report OET-LV bracketed unresolved Greek words such as ⟦πτωχοῦ⟧, but omit them from the per-version and WORST ENGLISH WORDS summary displays
    2026-11-20 Read the renamed OET-RV names table 'Explanation' column and accept the names in it, e.g., 'Yakobos' in '\\add !(James; Grk. Yakobos)\\add*'
    2026-11-21 OET-RV names table: Segment (OT/NT/DC) column added (with one row per segment) and 'GrkName' renamed 'SimplifiedTransliteration'
    2026-11-22 OET-RV names table 'Explanation' column split into 'NotesExplanation' (without the \\add !(…)\\add* markup) and 'CanonicalExplanation' (the inserted text)
    2026-11-26 Only count and mark possible misspellings in the displayed text, never inside a tag's attributes (e.g., a word link's title)
"""
from pathlib import Path
from csv import  DictReader
from collections import defaultdict
import logging
import re
import unicodedata

from BibleOrgSys import BibleOrgSysGlobals
from BibleOrgSys.BibleOrgSysGlobals import vPrint, fnPrint, dPrint
import bos_books_codes_py


LAST_MODIFIED_DATE = '2026-11-26' # by RJH
SHORT_PROGRAM_NAME = "spellCheckEnglish"
PROGRAM_NAME = "English Bible Spell Check"
PROGRAM_VERSION = '0.95'
PROGRAM_NAME_VERSION = f'{SHORT_PROGRAM_NAME} v{PROGRAM_VERSION}'

DEBUGGING_THIS_MODULE = False

# Only whitespace may separate accidental repetitions. Keep commas ("Lord, Lord"),
# sentence boundaries, slash alternatives, hyphens and possessives meaningful.
# The lookahead also finds both pairs in a three-word repetition.
REPEATED_WORD_REGEX = re.compile(
    r"(?<![\w’'/-])\b(?P<word>[^\W\d_]+(?:[’'][^\W\d_]+)*)(?=\s+(?P=word)(?![\w’'/-]))" )
URL_REGEX = re.compile( r'''(?<![\w@])(?:https?://|ftp://|www\.)[^\s<>"‘’“”]+''', re.IGNORECASE )
DASH_HYPHEN_REGEX = re.compile( r'-{2,}|(?<!\w)-|-(?!\w)' ) # Hyphens not joining two word characters


def _is_hebrew_or_greek_word( word:str ) -> bool:
    """Recognise source-language words, including vowel points and accents.

    Mixed Latin/script tokens and explicit untranslated markers still need review.
    Romanised Hebrew/Greek names continue through the English/name dictionaries.
    """
    if word.isascii():
        return False
    hasLetter = False
    for character in word:
        category = unicodedata.category( character )
        if category.startswith('L'):
            if not unicodedata.name( character, '' ).startswith(('HEBREW ', 'GREEK ')):
                return False
            hasLetter = True
        elif not category.startswith('M') and character not in '־׀׃׳״':
            return False
    return hasLetter


TED_DICT_FOLDERPATH = Path(__file__).parent.joinpath( '../../../Programming/RobH123/TED_Dict/sourceDicts/').resolve()
assert TED_DICT_FOLDERPATH.is_dir()
OET_LV_NAMES_TSV_FILEPATH = Path(__file__).parent.joinpath( '../../OpenEnglishTranslation--OET/derivedTexts/OET-LV_names_table.tsv' ).resolve()
assert OET_LV_NAMES_TSV_FILEPATH.is_file()
EXPECTED_OET_LV_NAMES_TSV_HEADER = 'TraditionalName\tLVName'
OET_RV_NAMES_TSV_FILEPATH = Path(__file__).parent.joinpath( '../../OpenEnglishTranslation--OET/translatedTexts/ReadersVersion/OET-RV_names_table.tsv' ).resolve()
assert OET_RV_NAMES_TSV_FILEPATH.is_file()
EXPECTED_OET_RV_NAMES_TSV_HEADER = 'TraditionalName\tSegment\tSimplifiedTransliteration\tRVName\tNotesExplanation\tCanonicalExplanation\tComment'


# Globals
# Prepopulate the word set with our exceptions
INITIAL_BIBLE_WORD_LIST = ['3.0','UTF','USFM', '©', 'CC0',
                    'OET','ESFM','v0.6','v0.7','Freely-Given.org','WORDTABLE','table.tsv', # in BSB and MSB with word-file tables
                    'EN','ENG',
                    'eBible.org','kjv.sfm',
                    'b','c','d','e',
                    's1','s2','r','+','LXX','Grk',
                    'nomina','Nomina','sacra',
                    'Deutercanon','Deuterocanonical','Deuterocanonicals',
                    'Gr','hb',

                    # Adjusted names, e.g., from Wycl but had 'Y' substituted for 'J'
                    'Abiyah',
                    'Benyamin',
                    'Yabesh',
                        'Yacob', 'Yairus', 'Yames',
                        'Yebusite','Yebusites', 'Yehoiakim', 'Yehoiada', 'Yehoshaphat',
                            'Yephthah',
                            'Yeremiah', 'Yericho', 'Yeroboam', 'Yerusalem',
                            'Yesse', 'Yesus','Yesu', 'Yezebel', 'Yezreel',
                        'Yhesus', 'Yhesu',
                        'Yoab', 'Yohn', 'Yonathan', 'Yordan', 'Yoseph', 'Yoses', 'Yoshua', 'Yosiah', 'Yotham',
                        'Yudah', 'Yudas', 'Yude', 'Yudea', 'Yudean', 'Yudeth',

                    # Hebrew months
                    'Tishrei',

                    # Specialist words
                    'aleph-bet', # Hebrew alphabet, e.g., LSV Psalm 119 headings
                    'black-grained','building-stone',
                    'covenant-loyalty','covenant-loyalties', # OET gloss for Hebrew ḥesed
                    'efod','el','emerald-looking',
                    'false-teachers','finely-ground','finely-spun',
                    'Halleluyah','house-servants',
                    'law-breaker',
                    'maschil','maskil','michtam',
                    'non',
                    'pass-over',
                    # Valid dictionary words absent from our word lists:
                    # https://www.merriam-webster.com/dictionary/suretyship
                    # https://www.merriam-webster.com/dictionary/whoremonger
                    'suretyship','whoremongers',
                    'tashheth','tent-making',

                    # ALL CAPS are used in Psalm Titles by the LSV
                    #   plus some translations use ALL CAPS for things like the sign on the cross, etc.
                    'THE','THAT','THIS','THESE','THINGS','HERE','THERE','THEM',
                    'WHAT','WHICH','WHO','WHEN','HOW',
                    'IS','AM','ARE','BE','BEING','SHALL','SHOULD','WILL',
                    'IN','OF','TO','FOR','UNTO','ACCORDING','WITH',
                    'THEY','THY','YOUR','OUR','US','HIMSELF','HIM','HIS','THEE',
                    'AND','NO','NOT','OR',

                    # T4T figurative speech abbreviations -- not required because they get deleted
                    # 'DOU','EUP','HYP','MET','MTY','PRS','RHQ','SIM',

                    # Various simple English words used in Psalm headings, etc.
                    'ABOMINATIONS','AFTER','ALL','ALSO','AMEN','AN','APOSTLE','APOSTLES','ASSOCIATED','AWAY',
                    'BASE','BEFORE','BEHOLD','BESEECH','BLESSED','BOOK','BORN','BRING',
                    'CALLED','CAME','CAPITAL','CAPTIVE','CAUSE','CERTAIN','CHALDEE','CHAP','CHAPTER','CHILD','CHILDREN',
                        'COME','COMING','COMMONLY',
                    'DIVINE','DO','DOVE',
                    'ELDER','END','EPISTLE',
                    'FALSE','FAR','FOUND','FROM',
                    'GENERAL','GLORY','GOOD','GOSPEL','GREEK',
                    'HARLOTS','HEAR','HEBREW','HELD','HELP','HIDING','HISTORY','HOLD','HOUSE',
                    'SENDING','WATCH','PUT','DEATH','DESTROY',
                    'PRAISE','GIVE','LOVE','SAW','SET','SON','NOW','SILENT','OFF','TAKING',
                    'SAVE','SERVANT','SERVANTS','MAN','MOON','MY','SONS','BURDEN','RIGHTEOUSNESS','LILY','TESTIMONY','TEACH','STRIVING',
                    'KING','KNOW','KNOWLEDGE','KNOWS',
                    'JEWS','YEWS','HAPPY','HOLY','HOLINESS','THRONE','PEACE','MOTHER','WOMEN','EARTH','GREAT','MYSTERY',
                    'EVIL','UNCLEAN','MEANING','REMEMBER',
                    'LET','LETTERS','LO',
                    'NAME','NATIONS','NEITHER','NOR','NOTES',
                    'ORIGINAL','OVER',
                    'PARABLE','PARABLES','PART','PERTAIN','PLACED','PRAYER','PREACHER','PROPHET','PROSTITUTES',
                    'RELEASE','RISE',
                    'SAID','SAY','SECRET','SECTION','SEE','SHEPHERD','SING','SOFT','STAR','STATUS','STRINGED','SUCCESS',
                    'ST','BRANCH','SALT','STRIKES',
                    'TAGS','TENTH','TEXT','THOSE','TRULY','TURN',
                    'UNKNOWN','UP','USE',
                    'VALLEY','VICTORY','VISION',
                    'WE','WAS','WHEREAS','WHOM','WILDERNESS','WISE','WOMAN','WORD','WORDS',

                    'ABADDON','ADAM','ADONAI','AGUR','ARTAHSHASHTE', 'ASAPH',
                    'BABYLON','BARUCH','BETHLEHEM',
                    'CHRIST',
                    'DAVID','DARIUS',
                    'ECCLESIASTICUS','ESDRAS',
                    'ISRAEL','ISRAELITES',
                    'JAH','JEHOVAH','JESUS','JOSEPH','JUDAH','JUDITH',
                    'LEMUEL','LOGOS',
                    'MOAB','MOSES',
                    'NAZARETH','NAZARENE',
                    'PAUL',
                    'SETH','SIRACH','SOLOMON',
                    'YEHOVAH','YESHUA','YESUS','YEWES','YOHN',

                    'A.D','B.C',
                    'TC','TD', # in footnotes
                    'MSS','MS',
                    'ONE','TWO','THREE','FOUR','FIVE','SIX','SEVEN','TWELVE','THOUSAND',
                    'FIRST','SECOND','THIRD','FOURTH','FIFTH',
                    'II','III','IV','X',
                    'ALEPH','BETH','GIMMEL','GIMEL','DALETH','HE','VAV','VAU','ZAYIN','ZAIN',
                        'HETH','CHETH','TETH','YODH','JOD','YOD','CAPH','KAPF','LAMEDH','LAMED',
                        'MEM','NUN','SAMEKH','SAMECH','AYIN','AIN','PE','TSADDI','TZADHE','TZADE','TZADDI',
                        'QOPH','KOPH','RESH','SIN','SHIN','SCHIN','TAV','TAU',

                    'MENE','MANE','TEKEL','TEQEL','THECEL', 'UPHARSIN','PERES','PHERES','PHARES','PHARSIN','PARSIN',
                    'Tabitha','Talitha','cumi',

                    'ULT','UST','BSB','MSB','BLB','OEB','NET','NRSV','WEB','WEBBE','WMB','WMBB',
                    'LSV','FBV','T4T','LEB','BBE','JPS','ASV','VLT','KJV','KJB',
                    'OSHB',
                    'kjv','nlt',

                    'GENESIS','EXODUS','LEVITICUS','NUMBERS','DEUTERONOMY','JOSHUA','JUDGES','RUTH',
                    'SAMUEL','KINGS','CHRONICLES','EZRA','NEHEMIAH','ESTHER','JOB','PSALMS','PROVERBS',
                    'ECCLESIASTES','SONG','SONGS','ISAIAH','JEREMIAH','LAMENTATIONS','EZEKIEL',
                    'DANIEL','HOSEA','JOEL','AMOS','OBADIAH','JONAH','MICAH',
                    'NAHUM','HABAKKUK','ZEPHANIAH','HAGGAI','ZECHARIAH','MALACHI',
                    'TOBIT','MACCABEES',
                    'MATTHEW','MARK','LUKE','JOHN','ACTS','ROMANS','CORINTHIANS',
                    'GALATIANS','EPHESIANS','PHILIPPIANS','COLOSSIANS','THESSALONIANS','TIMOTHY','TITUS','PHILEMON',
                    'HEBREWS','JAMES','PETER','JUDE','REVELATION',

                    'GEN','EXO','LEV','NUM','DEU', 'JOS','YOS', 'JDG','RUT','SA1','SA2','KI1','KI2','CH1','CH2','EZR','NEH','EST','YOB',
                    'PSA','PSAL','PRO','ECC','SNG','ISA', 'JER','YER', 'LAM','EZE','EZK','DAN','HOS', 'JOL','YOL',
                    'AMO','OBA','JNA','JON','MIC','NAH','NAM','HAB','ZEP','HAG','ZEC','MAL',
                    'LAO','GES','LES','ESG','ADE','PS2','TOB','WIS','SIR','BAR','PAZ','JDT','DAG',
                        'SUS','LYE','S3Y','BEL','MA1','MA2','MA3','MA4',
                    'MAT','MRK','LUK', 'JHN','YHN', 'ACT','ROM','CO1','CO2','GAL','EPH','PHP','COL','TH1','TH2','TI1','TI2','TIT',
                    'PHM','HEB', 'JAM','JAS','YAS', 'PE1','PE2','JN1','JN2','JN3','JDE','JUD','REV',
                    'Gen','Exo','Lev','Num','Deu','Chr','Rut','Psa','Psal','Prv','Hos','Zech','Mal',
                    'Matth','Mrk','Luk','Lk','Jhn','Jn','Act','Cor','Gal','Eph','Php','Col','Thess','Heb','Phm','Rev',

                    'v2','v3','v4','v5','v6','v8','v9','v13','v14','v15','v16','v19','v26','v27',

                    'ReMoV', # This is how we mark where we removed a complex word below
                    ]
INITIAL_BIBLE_WORD_SET = set( INITIAL_BIBLE_WORD_LIST )
assert len(INITIAL_BIBLE_WORD_SET) == len(INITIAL_BIBLE_WORD_LIST), f"{[w for w in INITIAL_BIBLE_WORD_LIST if INITIAL_BIBLE_WORD_LIST.count(w)>1]}" # Shouldn't be any duplicates above
# AMERICAN_SPELLINGS = ['baptized','baptizing','baptize','favors','favor','honors','honor','marvelous','neighbors','neighbor','realize','splendor','worshiped','worshiping']
# BRITISH_SPELLINGS = ['baptised','baptising','baptise','favours','favour','honours','honour','marvellous','neighbours','neighbour','realise','splendour','worshipped','worshipping']

PREAPPROVED_WORDS_TO_REMOVE = sorted([
            'God’s','GOD', 'LORD’S','LORD’s','LORD\'S','LORD\'s','LORDS','LORD', # Delete ALL CAPS versions, longest first (including LORDS)

            # Hyphenated names (would have been split up down below)
            'Almon-diblathaim','Al-tashheth','al-tashcheth','Al-taschith','al- tashcheth',
                'Aram-zobah',
            'Beer-sheba',
                'Ben-hadad','Bene-jaakan',
                'Beth-aven','Beth-eden', 'Beth-el','Beyt-El','Beth-horon','Beth-lehem','Beth-Peor',
                'Bikath-Aven','Bikat-Aven',
            'Hamath-zobah','Har-jearim','Hazar-enan',
            'Iye-abarim',
            'Jabesh-gilead',
            'Kadesh-barnea',
                'Kibroth-hattaavah',
                'Kiriath-jearim','Kirjath-jearim','Kirjah-jearim',
            'Lebo-hamath',
            'Maher-shalal-hash-baz',
            'Obed-edom',
            'Rab-shakeh','Ramoth-gilead','Rimmon-perez',

            # # Mangled names
            # 'Yoab','Yonathan',
            # 'Yesus', 'Yhesus', 'Yhesu', 'Yerusalem',
            # 'Yacob', 'Yames', 'Yohn', 'Yoseph', 'Yoses',

            # Fancy pronouns
            'you_all', #'you(sg)','you(ms)','you(fs)', 'your(sg)','your(pl)','your(ms)', 'yours(sg)','yours(pl)', 'yourself(m)',
            'You_all', #'You(sg)',
            #'it(f)', 'saying(ms)',

            # These contractions could have all been solved with a substitution rule,
            #   but doing it this way gives us a list of the contractions that are used in the OET
            'aren’t','Aren’t',
                'can’t','Can’t', 'could’ve', 'couldn’t','Couldn’t',
                'didn’t','Didn’t', 'doesn’t','Doesn’t', 'don’t','Don’t',
                'hadn’t', 'Hasn’t','hasn’t', 'haven’t','Haven’t',
                    'he’d','He’d', 'he’ll','He’ll', 'he’s','He’s',
                'I’d', 'I’ll', 'I’m', 'isn’t','Isn’t', 'It’d','it’d', 'it’ll','It’ll', 'I’ve',
                'mustn’t',
                'needn’t',
                'o’clock',
                'she’d','She’d', 'she’ll','She’ll',
                    'shouldn’t','Shouldn’t', 'should’ve',
                'that’d', 'that’ll','That’ll',
                    'there’d', 'there’ll','There’ll',
                    'they’d','They’d', 'they’ll','They’ll', 'they’re','They’re','they’ve','They’ve', '’twas',
                'you’d','You’d', 'you’ll','You’ll', 'you’re','You’re', 'you’ve','You’ve',
                'wasn’t','Wasn’t',
                    'We’d','we’d', 'we’ll','We’ll', 'we’re','We’re', 'weren’t','Weren’t', 'we’ve','We’ve',
                    'What’d','what’d', 'What’ll','what’ll', 'who’d', 'who’ll','Who’ll', 'who’re', 'who’ve', 'won’t','Won’t', 'would’ve', 'wouldn’t','Wouldn’t',

            # Other
            'EDOMITE','EDOM','DOM', # Gotta do that one first
            ], key=len, reverse=True) # Put longest first

# Odd but deliberate hyphenated forms used by only one version (not typos).
#   Valid compounds belong in TED_Dict EnglishDict.db (modern English) or BibleDict.db (Bible texts) instead.
VERSION_SPECIFIC_COMPOUNDS = {
    'OET-RV': ('OET-RV','OET-LV','Freely-Given','non-Paratext'),
    'OET-LV': ('OET-RV','OET-LV','Freely-Given','publication-ready','slash-separated','source-based','word-medial'),
    'YLT': ('age-during','age-duringly', 'stretched-out-arm','under-wine-vat','yesterday-night','like-affected','digged-wells'),
    'T4T': ('people-group','people-groups','people-clan'),
    'LSV': ('hyper-abound','hyper-abounded', 'soul-split','split-souled'),
    'Moff': ('a-blazing','a-budding','a-down','a-dread','a-drooping','a-flow','a-flower','a-gallop','a-mourning',
             'a-quiver','a-tremble','a-trembling','a-wanting'), # Archaic a- prefix
    'Wycl': ('to-braidide','to-brast','to-breking','to-brekith','to-brisid','to-broke','to-drawen','to-drawing','to-drawith',
             'to-drawun','to-foule','to-foulen','to-foulid','to-reende','to-rende','to-rent','to-terring','to-trad','to-traden',
             'to-trede','to-trodun', 'al-to', # Middle English intensive to- prefix
             'out-taken','out-forth'),
    }


BAD_ENGLISH_WORD_SET, BAD_GERMAN_WORD_SET, BAD_LATIN_WORD_SET = set(), set(), set()
BAD_ENGLISH_WORD_LIST, BAD_GERMAN_WORD_LIST, BAD_LATIN_WORD_LIST = [], [], []
TOTAL_ENGLISH_WORDS_CHECKED_COUNT = TOTAL_GERMAN_WORDS_CHECKED_COUNT = TOTAL_LATIN_WORDS_CHECKED_COUNT = 0
TOTAL_ENGLISH_MISSPELLING_COUNT = TOTAL_GERMAN_MISSPELLING_COUNT = TOTAL_LATIN_MISSPELLING_COUNT = 0
BAD_ENGLISH_COUNTS, BAD_GERMAN_COUNTS, BAD_LATIN_COUNTS = defaultdict(int), defaultdict(int), defaultdict(int)
MISPELLING_VERSION_REF_DICT = defaultdict( list )


OET_LV_NAMES_SET = set()
def load_OET_LV_names() -> bool:
    """'it’d',
    Load the names we use from the tsv names table
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"Loading {OET_LV_NAMES_TSV_FILEPATH}…" )
    with open( OET_LV_NAMES_TSV_FILEPATH, 'rt', encoding='utf-8') as inputTSVFile:
        initialTSVLines = inputTSVFile.read().rstrip().split( '\n' )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  {len(initialTSVLines):,} lines loaded from {OET_LV_NAMES_TSV_FILEPATH.name}.\n" )

    # Remove any BOM
    if initialTSVLines[0].startswith("\ufeff"):
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, "  Handling Byte Order Marker (BOM) at start of TSV file…")
        initialTSVLines[0] = initialTSVLines[0][1:]
    assert initialTSVLines[0] == EXPECTED_OET_LV_NAMES_TSV_HEADER

    # crossTestamentQuotes_tsv_rows = []
    dict_reader = DictReader(initialTSVLines, delimiter='\t' )
    for n, row in enumerate(dict_reader):
        lvName = row['LVName']
        OET_LV_NAMES_SET.add( lvName )
        if '-' in lvName: # Break up names like Beer-Sheva (as we split them below)
            for rvNameBit in lvName.split( '-' ):
                OET_LV_NAMES_SET.add( rvNameBit )


    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  Loaded {len(OET_LV_NAMES_SET):,} OET-LV names." )
    # print( list(OET_LV_NAMES_SET)[:10]); assert False, "We want to stop here"
    return True
# end of spellCheckEnglish.load_OET_LV_names


OET_RV_NAMES_SET = set()
def load_OET_RV_names() -> bool:
    """
    Load traditional, simplified transliteration, and RV names,
        and the names inside the 'NotesExplanation' text, e.g., 'James; Grk. Yakobos'.
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"Loading {OET_RV_NAMES_TSV_FILEPATH}…" )
    with open( OET_RV_NAMES_TSV_FILEPATH, 'rt', encoding='utf-8') as inputTSVFile:
        initialTSVLines = inputTSVFile.read().rstrip().split( '\n' )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  {len(initialTSVLines):,} lines loaded from {OET_RV_NAMES_TSV_FILEPATH.name}.\n" )

    # Remove any BOM
    if initialTSVLines[0].startswith("\ufeff"):
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, "  Handling Byte Order Marker (BOM) at start of TSV file…")
        initialTSVLines[0] = initialTSVLines[0][1:]
    assert initialTSVLines[0] == EXPECTED_OET_RV_NAMES_TSV_HEADER

    # crossTestamentQuotes_tsv_rows = []
    dict_reader = DictReader(initialTSVLines, delimiter='\t' )
    for row in dict_reader:
        explanation = re.sub( r'Grk\.', '', row['NotesExplanation'] or '' )
        explanationNames = [re.sub( r"['’]s?$", '', name ) for name in re.findall( r"[A-Z][\w'’-]*", explanation )]
        for name in [row[nameColumn] or '' for nameColumn in ('TraditionalName','SimplifiedTransliteration','RVName')] + explanationNames:
            name = name.strip().replace("'", '’') # Match OET HTML apostrophes.
            if not name:
                continue
            OET_RV_NAMES_SET.add( name )
            # The text checker splits alternatives and compounds, e.g.,
            # Boes/Boos, Yobed/Yobel and Beer-Sheva.
            if '-' in name or '/' in name:
                for nameBit in re.split( r'[-/]', name ):
                    nameBit = nameBit.strip()
                    if nameBit:
                        OET_RV_NAMES_SET.add( nameBit )


    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  Loaded {len(OET_RV_NAMES_SET):,} OET-RV names." )
    # print( list(OET_RV_NAMES_SET)[:10]); assert False, "We want to stop here"
    return True
# end of spellCheckEnglish.load_OET_RV_names


def _title_case_compound_is_known( word:str, wordSet:set ) -> bool:
    """
    Accept a capitalised hyphenated compound whose later parts are capitalised only for a heading or name style,
        e.g., 'Self-Denial' (self-denial), 'Beth-El' (Beth-el), 'Spirit-Guided' (Spirit-guided).
    """
    firstPart, laterParts = word.split( '-', 1 )
    return word.lower() in wordSet or f'{firstPart}-{laterParts.lower()}' in wordSet
# end of spellCheckEnglish._title_case_compound_is_known


ROMAN_NUMERAL_REGEX = re.compile( r'(?=[IVXLCDM])M{0,4}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})' )
def _respelt_name_or_numeral_is_known( word:str, versionAbbreviation:str, wordSet:set ) -> bool:
    """
    ClVg (translated) and KJB-1611 (modernised) deliberately respell J as Y in names,
        e.g., 'Yapheth' (Japheth), 'Kiryath-arba' (Kirjath-arba), so accept a word whose J spelling is known.
    The ClVg commentary also refers to chapters with Roman numerals, e.g., 'XXXIII'.
    """
    if versionAbbreviation not in ('ClVg','KJB-1611'): return False
    if versionAbbreviation == 'ClVg' and ROMAN_NUMERAL_REGEX.fullmatch( word ): return True
    if 'y' not in word.lower(): return False
    jWord = word.replace( 'y', 'j' ).replace( 'Y', 'J' )
    return jWord in wordSet or ('-' in jWord and _title_case_compound_is_known( jWord, wordSet ))
# end of spellCheckEnglish._respelt_name_or_numeral_is_known


AMERICAN_WORD_SET, BRITISH_WORD_SET = set(), set()
def load_dict_sources() -> bool:
    """
    Load the words from the SIL Toolbox source files.
    """
    global AMERICAN_WORD_SET, BRITISH_WORD_SET
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"Load English and Bible words from source dictionaries in {TED_DICT_FOLDERPATH}…" )

    AMERICAN_WORD_SET, BRITISH_WORD_SET = set(INITIAL_BIBLE_WORD_SET), set(INITIAL_BIBLE_WORD_SET)
    for dictFilename in ('EnglishDict.db','BibleDict.db'):
        dictFilepath = TED_DICT_FOLDERPATH.joinpath( dictFilename )
        with open( dictFilepath, 'rt', encoding='utf-8' ) as dictSourceFile:
            dictText = dictSourceFile.read()
        dictWords = dictText.split( '\n\\wd ')
        # print( f"{dictWords[0]=} {dictWords[1]=} {dictWords[2]=} {dictWords[-1]=}"); assert False, "We want to stop here"
        for entryStr in dictWords[1:]:
            entryLines = entryStr.rstrip().split( '\n' )
            # print( f"{entryLines=}")
            word = entryLines[0].rstrip()
            if '*' in word:
                word, subscript = word.split( '*', 1 )
                assert subscript.isdigit()
            if len( entryLines ) < 2 or not entryLines[1].startswith( '\\lg '):
                logging.warning( f"Skipping {dictFilename} entry without a '\\lg ' language line: {word!r}")
                continue
            language = entryLines[1][4:]
            mispelling = False
            for entryLine in entryLines[2:]:
                if entryLine.startswith( '\\ms '):
                    mispelling = True
                    break
            if not mispelling \
            and word not in ('ego','hade',): # Any technical or other English words which would be mispellings if used in a Bible
                if language != 'BRI':
                    AMERICAN_WORD_SET.add( word )
                if language != 'AME':
                    BRITISH_WORD_SET.add( word )
        # for line in dictSourceFile:
        #     line = line.rstrip( '\n' )
        #     if line.startswith( '\\wd '):
        #         word = line[4:]
        #         if '*' in word:
        #             word, subscript = word.split( '*', 1 )
        #             assert subscript.isdigit()
        #         BIBLE_WORD_SET.add( word )

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  Loaded {len(AMERICAN_WORD_SET):,} American and {len(BRITISH_WORD_SET):,} British and Bible words." )
    # print( BIBLE_WORD_LIST[:10]); assert False, "We want to stop here"
    return True
# end of spellCheckEnglish.load_dict_sources


USFM_CLOSED_FIELDS_TO_COMPLETELY_REMOVED = ('x','fig')
FOOTNOTE_OR_XREF_CALLER_REGEX = re.compile( '<span class="(fn|xr)Caller".+?</span>' ) # e.g., <span class="fnCaller">[<a title="Note: So the Syriac." href="#fn1">fn</a>]</span>
IMAGE_REGEX = re.compile( '<img [^<>]+?>' )
ANCHOR_LINK_REGEX = re.compile( '<a ([^<>]+?)>' )
RV_ADD_REGEX = re.compile( '<span class="RVadd" [^>]+?>' )
OET_FORMATTING_SPAN_REGEX = re.compile(
    r'<span class="(?:RVadd|add|addArticle|addCopula|addDirectObject|addExtra|addElided|addOwner|addPronoun|addReferent|addNumberChange|addPersonChange|addNegated|addTradName|addReword)(?: unsure)?"(?: title="[^"]*")?>' )
FOOTNOTE_PARAGRAPHS_REGEX = re.compile( '<p class="fn" id="fn[1-9][0-9]?">' )
FOOTNOTES_DIV_REGEX = re.compile( '<div id="footnotes" class="footnotes">.+?</div><!--footnotes-->' )
CROSSREFS_DIV_REGEX = re.compile( '<div id="crossRefs" class="crossRefs">.+?</div><!--crossRefs-->' )
DISPLAYED_TEXT_OR_TAG_RE = re.compile( r'[^<]+|<[^>]*>?' )

def _displayedTextPositions( HTMLText:str, word:str ) -> list[int]:
    """
    Return the start indexes of word in the displayed text of HTMLText,
        i.e., not inside a tag or its attributes (like a word link's title, e.g., 'Ἡρῴδης (Haʸrōᵢdaʸs, NMS)').
    """
    positions = []
    for match in DISPLAYED_TEXT_OR_TAG_RE.finditer( HTMLText ):
        if match.group(0).startswith( '<' ): continue
        ix = match.group(0).find( word )
        while ix != -1:
            positions.append( match.start() + ix )
            ix = match.group(0).find( word, ix + 1 )
    return positions
# end of spellCheckEnglish._displayedTextPositions


def _markWordAt( HTMLText:str, word:str, position:int, title:str, className:str ) -> str:
    """
    Wrap the word that starts at position in a span with the given title and class.
    """
    assert HTMLText[position:position+len(word)] == word, f"{word=} {position=} {HTMLText[position:position+len(word)]=}"
    return f'{HTMLText[:position]}<span title="{title}" class="{className}">{word}</span>{HTMLText[position+len(word):]}'
# end of spellCheckEnglish._markWordAt


def spellCheckAndMarkHTMLText( versionAbbreviation:str, ref:str, HTMLTextToCheck:str, originalHTMLTextForDebugging:str, state ) -> str:
    """
    Puts a span around suspected misspelt words

    Handles a number of different English traditions,
        e.g., both straight and typographic apostrophes and quotes, etc.
    """
    global TOTAL_ENGLISH_WORDS_CHECKED_COUNT, TOTAL_ENGLISH_MISSPELLING_COUNT, TOTAL_GERMAN_WORDS_CHECKED_COUNT, TOTAL_GERMAN_MISSPELLING_COUNT, TOTAL_LATIN_WORDS_CHECKED_COUNT, TOTAL_LATIN_MISSPELLING_COUNT

    BBB = ref[:3]
    # DEBUGGING_THIS_MODULE = 99 if BBB=='TOB' else False

    location = f'{versionAbbreviation} {ref}'
    if len(AMERICAN_WORD_SET) < 10_000:
        load_dict_sources()
        load_OET_LV_names()
        load_OET_RV_names()

    #if versionAbbreviation in ( 'ULT','UST', 'NET', 'BSB','BLB', 'WEB','WMB', 'LSV', 'FBV', 'LEB', 'ASV', 'Wbstr' ):
    if state.BibleLanguages[versionAbbreviation] == 'EN-USA':
         wordSetName = 'USA'
         wordSet = AMERICAN_WORD_SET
         wordSet.add( 'HONORS' )
    # elif versionAbbreviation in ( 'OET-RV','OET-LV', 'OEB', 'WEBBE','WMBB', 'BBE','Moff','JPS','DRA','YLT','Drby','RV', 'KJB-1769','KJB-1611', 'Bshps','Gnva','Cvdl', 'TNT','Wycl', 'Luth','ClVg' ):
    elif state.BibleLanguages[versionAbbreviation] == 'EN-UK' \
    or state.BibleLanguages[versionAbbreviation] in ('GER','LAT'): # These ones should have been translated
         wordSetName = 'UK'
         wordSet = BRITISH_WORD_SET
    else:
        raise ValueError( f"Unknown spell-check language for {versionAbbreviation} {state.BibleLanguages[versionAbbreviation]=}" )


    # Specific words expected in specific versions
    if versionAbbreviation in ('OET','OET-RV','OET-LV'):
        wordSet.update( (
                        '\\jmp', '_', '_\\em*about', '_\\em*all', '_\\em*caring\\em',
                        # 'href="https','openscriptures.org','en.wikipedia.org', # Website refererences
                        # 'wpmu2.azurewebsites.net', 'www.GotQuestions.org', 'www.biblicalarchaeology.org', 'www.billmounce.com', 'www.sil.org','textandcanon.org',
                        # 'armstronginstitute.org','bibleDifferences.net','bibleandtech.blogspot.com','bibledifferences.net','biblestudyresources','commentary.html','judas%E2%80%99','tongue%E2%80%9D', 'Yeshua%E2%80%99',
                        # 'mounce', 'openenglishbible', 'scrollandscreen.com', 'UASVBible.org', 'given.org', 'GitHub.com', 'GreekCNTR.org', # Websites
                        # '%E2%80%9Cdivided','%E2%80%9Cjew%E2%80%9D','v=66013018',
                        # 'Amots','Tsor',
                        'ox[en','ash[es',
                        ),
                    OET_LV_NAMES_SET )
        if versionAbbreviation == 'OET-LV':
            wordSet.update( (
                            'ScriptedBibleEditor', 'ScriptedOTUpdates','ScriptedVLTUpdates',
                            'LV_OT_word_table.tsv', 'LV_NT_word_table.tsv',
                            'unsalty',
                            # 'Dawid','Efrayim','Farisaios','Galilaia','Pilatos',
                            ) )
        elif versionAbbreviation == 'OET-RV':
            wordSet.update( OET_RV_NAMES_SET )
    elif versionAbbreviation in ('UST','ULT','UHB','UGNT'):
        wordSet.update( ('unfoldingWord®','unfoldingWord','tc','en',) )
    elif versionAbbreviation == 'NET':
        wordSet.update( ('CAP',) )
    elif versionAbbreviation == 'LSV': # Ordinary ALL CAPS words/names use the dictionary below.
        wordSet.update( ('SHIGGAION',) ) # Psalm 7 heading: specialist term missing from our dictionaries
    elif versionAbbreviation == 'KJB-1611': # Allow their U P P E R C A S E Book headings and 1611 forms
        wordSet.update( (
                        'B','C','D','E','F','G','H','J','K','L','M','N','O','P','Q','R','S','T','U','V','W','X','Y','Z',
                        'Lamasabachthani','lamasabachthani',
                        'yearim',
                        # Names in the KJB-1611 spelling with J→Y modernisation.
                        'Yabbok','Yachin','Yaphet',
                        'Yechonias','Yephunneh','Yerubbaal','Yerimoth','Yedaiah','Yethro','Yehoiachin','Yeush','Yether',
                        'Yoacim','Yobab','Yoktan','Yona','Yonathas','Yoppa','Yosaphat','Yozabad',
                        'Yuda',
                        ) )
    # elif versionAbbreviation in ('RV','AST',): # Handle long UPPER CASE titles
    #     wordSet.update( ('FIRST','SECOND','THIRD','FOURTH','FIFTH','COMMONLY','CALLED','MOSES',) )
    elif versionAbbreviation in ('DRA','YLT','RV'):
        wordSet.update( ('baptized',) )
    elif versionAbbreviation == 'Luth':
        wordSet.update( ('EI','Yuda','fiancé(e','asabthani','kumi') ) # (Final parenthesis gets removed)
        wordSet.update( ('Tsevaot','Syrophoenicia') ) # Hebrew title and the region in Mark 7:26
        # Reviewed name forms produced by the German table (and the Aramaic of Daniel 5:25-28)
        wordSet.update( ('Adramyttian','Ahuzai','Archi-Ataroth','Ashtaroth-Karnaim','Asshurite','Baalath-beer-Ramath',
                         'Beth-rechab','Beth-shemites','Bethlehem-judah','Bethlehemites','Cushitess','Ekronite',
                         'Geba-benjamin','Gedolim','Gezrite','Gibeah-benjamin','Gilonites','Horonites','Ir-heres','Ittah',
                         'Jehielites','Mijamin-Moadiah','Parbar','Shamariah','Siccuth','Thyatiran',
                         'tekel','Tekel','upharsin',
                         ) )
    elif versionAbbreviation == 'ClVg':
        wordSet.update( ('carmel', # No idea why this isn't capitalised in ClVg ???
                         'Moyses','Sion','Yuda',
                         'IESVS',
                         'ELLEH','HADDEBARIM',
                         'VAIICRA','ISICHIUS',
                         # The following are abbreviations of reference works used in the Vulgate footnotes
                         'ADAMAN','ADAMANT', 'ÆNEID', 'ALBINUS','ALBIN', 'ALCUIN','ALC', 'ALEX', 'AMB','AMBR','AMBROS', 'ANSELM', 'ANT', 'APOLLI', 'AUG',
                         'BASIL', 'BEDA','BED',
                         'CAS','CASS', 'CC','CCC','CCCC', 'CHARIAT', 'CHRYS','CHRYSOST', 'CLEM', 'CYPR', 'CYRILL',
                         'DIOD',
                         'EUCHERIUS','EUCH', 'EUTHYM', 'EX',
                         'GERG','GREC','GREG',
                         'HAYMO','HAYM', 'HIERON','HIER', 'HILAR','HIL', 'HIPPOLYT','HIPP',
                         'IDEM','ID', 'IOD', 'IRENÆUS', 'ISICH','ISID', 'JUSTIN','YUSTIN',
                         'LEO',
                         'MAG',
                         'NYSS', 'ORIG',
                         'PATERIUS', 'PROCOP',
                         'RAB', 'REMIG','REMI','REM', 'RUPERT',
                         'SEPTUAG', 'SEVERIANUS', 'STRAB', 'STRAR', 'SYM',
                         'TERT', 'THEOD','THEODOR', 'THEOPH','THEOP',
                         'VICT',
                         'XIS', 'XES',
                         'ZACH','ZAC',
                         ) )
        # Reviewed names and English terms in the translated commentary. Keep this
        # explicit: accepting every table output would also hide damaged translations.
        wordSet.update( ('Cassiodorus','Ebionites','Eunomius','Eutychians','Eutyches',
                         'Hegesippus','Helvidius','Hesta','Machaerus','Manichaean','Montanus',
                         'Origen','Photinus','Sebaste','Tertullian','Vespasian',
                         'Yabin','Yeconiah','Yeduthun','Yonadab','Yosephus','Yulian','Yupiter','Zebub',
                         'catechumens','schismatics','tetrarchies',
                         'sor', # Explicit Hebrew transliteration in the commentary on Psalm 82:8
                         'Adullamites','Ashdoth','Bene-jaakan','Bithynians','Cappadocians','Coan','Cuthites','Diospolis',
                         'Eleutheropolis','Eucherius','Fabiola','Hexaemeron','Itureans','Manichaeans','Nethinim',
                         'Simplician','Timnathah',
                         'lictors','obelus',
                         'OLD','NAMES', # Exodus heading: the Hebrew and Latin book titles
                         'h','k','m','n','p','y', # Letters (and the 'p.' page abbreviation) discussed in the commentary
                         # Places, peoples, heresies and writers named in the commentary (or KJV forms not in our dictionaries)
                         'Abi-gibeon','Abrahamites','Adeodatus','Aelia','Alypius','Amanus','Amulius','Anastasius','Apamea',
                         'Areopolis','Arsinoite','Asphaltites','Aurelian','Batanaea','Bekah','Beth-anathites','Carpocratians',
                         'Carthaginians','Chromatius','Chrysostom','Chushan','Cilicians','Citium','Cophen','Ctesiphon',
                         'Diocaesarea','Eben-bohan','Edessa','Epiphanius','Fadus','Gades','Gebirah','Gergesa','Gidgad','Gischala',
                         'Grunnius','Haammonai','Hesychius','Kedumim','Luciferians','Marcellinus','Mazaca','Methoar','Mishor',
                         'Nabataea','Nepotian','Ninus','Novatians','Orosius','Parvarim','Paterius','Pelagians','Phutites',
                         'Rhinocorura','Sabellius','Salernitans','Samosatene','Shamariah','Simoniacs','Tanais','Tekel',
                         'Thalassa','Thalasson','Thekemina','Thyatirans','Tyconius','Volusianus','Zarephathite',
                         'ADAMANTIUS','Atha','Basilides','Candaces','Celtiberia','Ebion','Epimenides','Eutychius','Gemel',
                         'Magala','Maozim','Maran','Marcion','Nitria','Paneas','Pella','Philo','Rabanus','Suetonius',
                         'Valentinus','Victorinus',
                         'Abel-beth','Aelius','Aeolians','Ahiel','Artabanus','Bosphorus','Chesdim','Damasus','Gabalene',
                         'Maximinus','Nisibis','Sinnius',
                         'Beth-shemites','Judaizers',
                         'JEHOSHUA','JOSEPHUS','Jovinian', # Respelt with Y
                         'glede','tsadi','yod', # KJV bird (Deuteronomy 14:13), and Hebrew letters
                         ) )
    wordSet.update( VERSION_SPECIFIC_COMPOUNDS.get( versionAbbreviation, () ) )

    # vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  Checking spelling of {versionAbbreviation} {ref} '{originalHTMLText}' …" )
    # if '0' not in ref and '-1' not in ref: assert False, "We want to stop here"
    checkedHTMLText = HTMLTextToCheck

    # Clean up spaces
    cleanedTextToCheck =  ( HTMLTextToCheck
                    .replace( '\n<br>\u2002⇔\u202f', ' ' )
                    .replace( ' ', ' ' )
                    .replace( ' ', ' ' )
                    .replace( '&nbsp;', ' ' ).replace( '\xA0', ' ' )
                    .replace( '\u202f', ' ' ).replace( '\u200b', ' ' )
                    .replace( '\n<br>', ' ' )
                    .replace( '<br>', ' ' )
                    .replace( '\n', ' ' )
                    .replace( '   ', ' ' ).replace( '  ', ' ' )
                    )

    # Remove unwanted HTML crud
    if versionAbbreviation == 'T4T':
        cleanedTextToCheck =  ( cleanedTextToCheck
                    .replace( '<span title="alternative translation">◄</span>', '' )
                    .replace( '►', '' ) # Delete end of alternative translation

                    # Some of these can occur doubly, e.g., [MET, DOU], so that's what the second column here covers (without the square brackets)
                    .replace( '<span class="t4tFoS" title="apostrophe (figure of speech)">[APO]</span>', '' ).replace( '<span class="t4tFoS" title="apostrophe (figure of speech)">APO</span>', '' )
                    .replace( '<span class="t4tFoS" title="chiasmus (figure of speech)">[CHI]</span>', '' ).replace( '<span class="t4tFoS" title="chiasmus (figure of speech)">CHI</span>', '' )
                    .replace( '<span class="t4tFoS" title="doublet (figure of speech)">[DOU]</span>', '' ).replace( '<span class="t4tFoS" title="doublet (figure of speech)">DOU</span>', '' )
                    .replace( '<span class="t4tFoS" title="euphemism (figure of speech)">[EUP]</span>', '' ).replace( '<span class="t4tFoS" title="euphemism (figure of speech)">EUP</span>', '' )
                    .replace( '<span class="t4tFoS" title="hendiadys (figure of speech)">[HEN]</span>', '' )
                    .replace( '<span class="t4tFoS" title="hyperbole (figure of speech)">[HYP]</span>', '' ).replace( '<span class="t4tFoS" title="hyperbole (figure of speech)">HYP</span>', '' )
                    .replace( '<span class="t4tFoS" title="idiom (figure of speech)">[IDM]</span>', '' ).replace( '<span class="t4tFoS" title="idiom (figure of speech)">IDM</span>', '' )
                    .replace( '<span class="t4tFoS" title="irony (figure of speech)">[IRO]</span>', '' ).replace( '<span class="t4tFoS" title="irony (figure of speech)">IRO</span>', '' )
                    .replace( '<span class="t4tFoS" title="litotes (figure of speech)">[LIT]</span>', '' ).replace( '<span class="t4tFoS" title="litotes (figure of speech)">LIT</span>', '' )
                    .replace( '<span class="t4tFoS" title="metaphor (figure of speech)">[MET]</span>', '' ).replace( '<span class="t4tFoS" title="metaphor (figure of speech)">MET</span>', '' )
                    .replace( '<span class="t4tFoS" title="metonymy (figure of speech)">[MTY]</span>', '' ).replace( '<span class="t4tFoS" title="metonymy (figure of speech)">MTY</span>', '' )
                    .replace( '<span class="t4tFoS" title="personification (figure of speech)">[PRS]</span>', '' ).replace( '<span class="t4tFoS" title="personification (figure of speech)">PRS</span>', '' )
                    .replace( '<span class="t4tFoS" title="rhetorical question (figure of speech)">[RHQ]</span>', '' ).replace( '<span class="t4tFoS" title="rhetorical question (figure of speech)">RHQ</span>', '' )
                    .replace( '<span class="t4tFoS" title="sarcasm (figure of speech)">[SAR]</span>', '' ).replace( '<span class="t4tFoS" title="sarcasm (figure of speech)">SAR</span>', '' )
                    .replace( '<span class="t4tFoS" title="simile (figure of speech)">[SIM]</span>', '' ).replace( '<span class="t4tFoS" title="simile (figure of speech)">SIM</span>', '' )
                    .replace( '<span class="t4tFoS" title="symbol (figure of speech)">[SYM]</span>', '' )
                    .replace( '<span class="t4tFoS" title="synecdoche (figure of speech)">[SYN]</span>', '' ).replace( '<span class="t4tFoS" title="synecdoche (figure of speech)">SYN</span>', '' )
                    .replace( '<span class="t4tFoS" title="triple (figure of speech)">[TRI]</span>', '' )
                    )
    elif versionAbbreviation == 'MSB':
        cleanedTextToCheck =  ( cleanedTextToCheck
                    .replace( '<span title="Word (or format) different in MSB" class="hilite">', '' )
                    )
    elif 'OET' in versionAbbreviation:
        cleanedTextToCheck = OET_FORMATTING_SPAN_REGEX.sub( '', cleanedTextToCheck )
        cleanedTextToCheck =  ( cleanedTextToCheck
                    # NOTE: Narrow no-break space in the following three lines has already been changed above to a regular space
                    # .replace( '<span class="synonParr" title="synonymous parallelism">≈ </span>', '' )
                    # .replace( '<span class="antiParr" title="antithetic parallelism">^ </span>', '' )
                    # .replace( '<span class="synthParr" title="synthetic parallelism">→ </span>', '' )
                    
                    # .replace( '<span class="reordered" title="The RV translation reversed the text order from the original">⇔</span>', '' )

                    .replace( '<span class="addArticle" title="added article">', '' )
                    .replace( '<span class="addArticle unsure" title="added article (less certain)">', '' )
                    .replace( '<span class="addDirectObject" title="added direct object">', '' )
                    .replace( '<span class="addDirectObject unsure" title="added direct object (less certain)">', '' )
                    # .replace( '<span class="addElided" title="added elided info">', '' )
                    # .replace( '<span class="addElided unsure" title="added elided info (less certain)">', '' )
                    .replace( '<span class="addExtra" title="added implied info">', '' )
                    .replace( '<span class="addExtra unsure" title="added implied info (less certain)">', '' )
                    # .replace( '<span class="addNegated" title="negated">', '' )
                    # .replace( '<span class="addNegated unsure" title="negated (less certain)">', '' )
                    # .replace( '<span class="addOwner" title="added ‘owner’">', '' )
                    # .replace( '<span class="addOwner unsure" title="added ‘owner’ (less certain)">', '' )
                    # .replace( '<span class="addNumberChange" title="changed number">', '' )
                    # .replace( '<span class="addNumberChange unsure" title="changed number (less certain)">', '' )
                    # .replace( '<span class="addPersonChange" title="changed person">', '' )
                    # .replace( '<span class="addPersonChange unsure" title="changed person (less certain)">', '' )
                    # .replace( '<span class="addPronoun" title="used pronoun">', '' )
                    # .replace( '<span class="addPronoun unsure" title="used pronoun (less certain)">', '' )
                    # .replace( '<span class="addReferent" title="inserted referent">', '' )
                    # .replace( '<span class="addReferent unsure" title="inserted referent (less certain)">', '' )
                    # .replace( '<span class="addTradName" title="traditional name">', '' )
                    # # .replace( '<span class="addTradName unsure" title="traditional name (less certain)">', '' )
                    # .replace( '<span class="updatedMeasure" title="updated measure">', '' )
                    # # .replace( '<span class="updatedMeasure unsure" title="updated measure (less certain)">', '' )
                    # .replace( '<span class="addReword" title="reworded">', '' )
                    # .replace( '<span class="addReword unsure" title="reworded (less certain)">', '' )
                    # .replace( '<span class="RVadd unsure" title="added info (less certain)">', '' ) # (plain) RVadd is removed by RegEx
                    )
        if versionAbbreviation == 'OET-RV':
            cleanedTextToCheck =  ( cleanedTextToCheck
                    # NOTE: Narrow no-break space in the following three lines has already been changed above to a regular space
                    .replace( '<span class="synonParr" title="synonymous parallelism">≈ </span>', '' )
                    .replace( '<span class="antiParr" title="antithetic parallelism">^ </span>', '' )
                    .replace( '<span class="synthParr" title="synthetic parallelism">→ </span>', '' )
                    
                    .replace( '<span class="reordered" title="The RV translation reversed the text order from the original">⇔</span>', '' )

                    .replace( '<span class="addElided" title="added elided info">', '' )
                    .replace( '<span class="addElided unsure" title="added elided info (less certain)">', '' )
                    .replace( '<span class="addNegated" title="negated">', '' )
                    .replace( '<span class="addNegated unsure" title="negated (less certain)">', '' )
                    .replace( '<span class="addOwner" title="added ‘owner’">', '' )
                    .replace( '<span class="addOwner unsure" title="added ‘owner’ (less certain)">', '' )
                    .replace( '<span class="addNumberChange" title="changed number">', '' )
                    .replace( '<span class="addNumberChange unsure" title="changed number (less certain)">', '' )
                    .replace( '<span class="addPersonChange" title="changed person">', '' )
                    .replace( '<span class="addPersonChange unsure" title="changed person (less certain)">', '' )
                    .replace( '<span class="addPronoun" title="used pronoun">', '' )
                    .replace( '<span class="addPronoun unsure" title="used pronoun (less certain)">', '' )
                    .replace( '<span class="addReferent" title="inserted referent">', '' )
                    .replace( '<span class="addReferent unsure" title="inserted referent (less certain)">', '' )
                    .replace( '<span class="addTradName" title="traditional name">', '' )
                    # .replace( '<span class="addTradName unsure" title="traditional name (less certain)">', '' )
                    .replace( '<span class="updatedMeasure" title="updated measure">', '' )
                    # .replace( '<span class="updatedMeasure unsure" title="updated measure (less certain)">', '' )
                    .replace( '<span class="addReword" title="reworded">', '' )
                    .replace( '<span class="addReword unsure" title="reworded (less certain)">', '' )
                    .replace( '<span class="RVadd unsure" title="added info (less certain)">', '' ) # (plain) RVadd is removed by RegEx
                    )
    cleanedTextToCheck =  ( cleanedTextToCheck
                    .replace( '<div>', '' )
                    .replace( f'<span class="{versionAbbreviation}_verseTextChunk">', '' ).replace( f'<span class="{versionAbbreviation}_trans">', '' )
                    .replace( '<span class="nd">L<span style="font-size:.75em;">ORD</span></span>s', 'LORDs' )
                    .replace( '<span class="nd">L<span style="font-size:.75em;">ORD</span></span>', 'LORD' )
                    .replace( '<hr class="line-before-footnotes">', '' ).replace( '<hr class="line-before-xrefs">', '' )

                    .replace( '</span>s ', '</span> ' ).replace( '</span>s:', '</span>:' ) # LORDs
                    )
    divMarkersToRemove = [ 'bookHeader','bookIntro',
                      'iot',
                      'section','s1',
                      'verseText',
                    ]
    if 'OET' not in versionAbbreviation: divMarkersToRemove.append( 'footnotes' )
    for divMarker in divMarkersToRemove:
        cleanedTextToCheck =  cleanedTextToCheck.replace( f'<div class="{divMarker}">', '' ).replace( f'<!--{divMarker}-->', '' )
    for paragraphMarker in ( 'id','rem',
                        'mt1','mt2','mt3','mt4',
                        'imt1','iot','io1','io2','is1','is2','ip','im',
                        'iex', # For KJB-1611
                        'ms1','ms2', 'mr',
                        's1','s2',
                        'p', # OEB CH1_-1:0 uses p instead of ip!
                        'q1', # Not sure why I had to add this for Moffat HOS
                        'fn',
                        ):
        cleanedTextToCheck =  cleanedTextToCheck.replace( f'<p class="{paragraphMarker}">', '' ).replace( f'<!--{paragraphMarker}-->', '' )
    for spanMarker in ('add','addArticle','addExtra','addCopula','addDirectObject','addOwner',
                       'untr','nominaSacra',
                       'ior', 'vp',
                       'nd','wj','d','bk','qt','sc',
                       'qs','sig','sls','tl',
                        'ft','fk','fq','fqa','fl', 'fnRef','fnText', 'xt', # 'f', # We intentionally omit 'fr' -- why???
                        'li1','li2','li3',
                        'v', # for verse spans on parallel and interlinear pages
                        'theb','va', # in NET
                        'wh', # in DAG/DNG
                        'ul',
                        'noLinkYet',
                        'zr','z0','z1','z2','z3','z4','z5', 'zrhilite','z1hilite','z2hilite','z3hilite','z4hilite','z5hilite'
                        ):
        cleanedTextToCheck =  cleanedTextToCheck.replace( f'<span class="{spanMarker}">', '' )
    cleanedTextToCheck =  cleanedTextToCheck.replace( f'<span class="{versionAbbreviation}_chapterIntro">', '' )
    for formatField in ('i','b','em','small','sup','sub'):
        cleanedTextToCheck =  cleanedTextToCheck.replace( f'<{formatField}>', '' ).replace( f'</{formatField}>', '' )
    cleanedTextToCheck = FOOTNOTE_OR_XREF_CALLER_REGEX.sub( '', cleanedTextToCheck )
    # print(( f"\nspellCheck( {versionAbbreviation} {ref} after fn clean:\n{cleanedText=}\nfrom {HTMLTextToCheck=}\nfrom {originalHTMLTextForDebugging} )"))
    assert '<span class="fnCaller"' not in cleanedTextToCheck, f"Unexpected remaining fnCaller in {versionAbbreviation} {ref}\n{cleanedTextToCheck=}\nfrom {originalHTMLTextForDebugging=}"
    cleanedTextToCheck = IMAGE_REGEX.sub( '', cleanedTextToCheck )
    cleanedTextToCheck = ANCHOR_LINK_REGEX.sub( '', cleanedTextToCheck )
    # print(( f"\nspellCheck( {versionAbbreviation} {ref} after anchor clean:\n{cleanedText=}\nfrom {HTMLTextToCheck=}\nfrom {originalHTMLTextForDebugging} )"))
    assert '<a ' not in cleanedTextToCheck, f"Unexpected remaining anchor in {versionAbbreviation} {ref}\n{cleanedTextToCheck=}\nfrom {originalHTMLTextForDebugging=}"
    cleanedTextToCheck = RV_ADD_REGEX.sub( '', cleanedTextToCheck )
    cleanedTextToCheck = CROSSREFS_DIV_REGEX.sub( '', cleanedTextToCheck )
    assert '<div id="crossRefs"' not in cleanedTextToCheck, f"Unexpected xref in {versionAbbreviation} {ref}\n{cleanedTextToCheck=}\nfrom {originalHTMLTextForDebugging=}"
    if versionAbbreviation in ('OET-RV','OET-LV'): # we want to check the actual footnote content
        cleanedTextToCheck = cleanedTextToCheck.replace( '<div id="footnotes" class="footnotes">', '' ).replace( '</div><!--footnotes-->', '' )
        if '-1' not in ref:
            assert '<div ' not in cleanedTextToCheck and '</div>' not in cleanedTextToCheck, f"Unexpected remaining div in {versionAbbreviation} {ref}\n{cleanedTextToCheck=}\nfrom {originalHTMLTextForDebugging=}"
        cleanedTextToCheck = FOOTNOTE_PARAGRAPHS_REGEX.sub( '', cleanedTextToCheck )
    else: # we won't bother checking footnote content for most versions, so delete the whole thing
        cleanedTextToCheck = FOOTNOTES_DIV_REGEX.sub( '', cleanedTextToCheck )
        assert '#fn' not in cleanedTextToCheck, f"Unexpected fn in {versionAbbreviation} {ref}\n{cleanedTextToCheck=}\nfrom {originalHTMLTextForDebugging=}"
    if '>9:19<' not in cleanedTextToCheck and '>13:20<' not in cleanedTextToCheck and '>30:12<' not in cleanedTextToCheck \
    and '>1:54<' not in cleanedTextToCheck and '>8:11<' not in cleanedTextToCheck: # LES 9:19, 13:20 and SIR 30:12 and MA1 1:54 and MA2 8:11-- I've been unable to determine the fault here!!!
        assert '<span' not in cleanedTextToCheck, f"Unexpected remaining <span for spell-check in {versionAbbreviation} {ref}\n{cleanedTextToCheck=}\nfrom {originalHTMLTextForDebugging=}"
        assert ' class="' not in cleanedTextToCheck, f"Unexpected remaining class for spell-check in {versionAbbreviation} {ref}\n{cleanedTextToCheck=}\nfrom {originalHTMLTextForDebugging=}"
        assert ' title="' not in cleanedTextToCheck, f"Unexpected remaining title for spell-check in {versionAbbreviation} {ref}\n{cleanedTextToCheck=}\nfrom {originalHTMLTextForDebugging=}"
        assert ' id="' not in cleanedTextToCheck, f"Unexpected remaining id for spell-check in {versionAbbreviation} {ref}\n{cleanedTextToCheck=}\nfrom {originalHTMLTextForDebugging=}"
        assert ';margin' not in cleanedTextToCheck, f"Unexpected remaining margin for spell-check in {versionAbbreviation} {ref}\n{cleanedTextToCheck=}\nfrom {originalHTMLTextForDebugging=}"
    for htmlEntity in ('table','tr','td'):
        cleanedTextToCheck =  cleanedTextToCheck.replace( f'<{htmlEntity}>', '' ).replace( f'</{htmlEntity}>', '' )
    cleanedTextToCheck = cleanedTextToCheck.replace( '</span>', '' ).replace( '</p>', '' ).replace( '</div>', '' ).replace( '</a>', '' )
    if '>9:19' in cleanedTextToCheck or '>13:20' in cleanedTextToCheck or '>30:12' in cleanedTextToCheck or '>1:54' in cleanedTextToCheck or '>8:11' in cleanedTextToCheck: # LES 9:19 and 13:20 -- I've been unable to determine the faults here!!!
        print( f"SPELLCHECK: WHY!!! Unexpected html markers for spell-check in {versionAbbreviation} {ref}\n{cleanedTextToCheck=}\nfrom {originalHTMLTextForDebugging=}" )
    else:
        assert '<' not in cleanedTextToCheck and '>' not in cleanedTextToCheck, f"Unexpected html markers in {versionAbbreviation} {ref}\n{cleanedTextToCheck=}\nfrom {originalHTMLTextForDebugging=}"

    # Detect repetitions before spelling cleanup removes punctuation, gloss
    # separators and possessives. Otherwise "Lord, Lord" or "love(n)/love(v)"
    # can become false reports of "Lord Lord" or "love love".
    repeatedWords = [match.group('word') for match in REPEATED_WORD_REGEX.finditer(cleanedTextToCheck)
                     if match.group('word') not in ('had','that','ad','sie')
                     and not (state.BibleLanguages[versionAbbreviation].startswith('EN')
                              and _is_hebrew_or_greek_word(match.group('word')))]

    # Remove URLs while paths, queries and escaped filenames are still intact.
    # Doing this after repetition detection avoids joining words across a URL.
    # Only the checking copy changes: link text and ordinary anchor labels remain
    # untouched in the HTML returned to the caller.
    cleanedTextToCheck = URL_REGEX.sub( ' ', cleanedTextToCheck )

    # Now general or punctuation clean-ups
    cleanedTextToCheck =  ( cleanedTextToCheck
                    .replace( '\n', ' ' ) # Treat newlines as spaces
                    .replace( '—', ' ' ).replace( '–', ' ' ) # Treat em-dashes and en-dashes as spaces
                    .replace( '…', ' ').replace( '...', ' ') # Treat ellipsis as spaces
                    .replace( '/', ' ' ) # Treat forward slash as spaces (sometimes used to separate alternate words like 'dew/rain')
                    .replace( '_', ' ' ) # Treat underlines as spaces
                    .replace( '{', '' ).replace( '}', '' ) # Delete braces
                    .replace( '¶', '' ) # Delete pilcrow
                    .replace( '⇔', '' ).replace( '§', '' ).replace( '•', '' ) # Delete derived USFM format markers
                    .replace( '’s', "'s" ) # Change apostrophe
                    )
    if versionAbbreviation == 'OET-LV':
        cleanedTextToCheck =  ( cleanedTextToCheck
                        .replace( '˓', '' ).replace( '˒', '' ) # Around gloss-helpers
                        )
    elif versionAbbreviation == 'LSV':
        # Let the existing possessive cleanup also handle ALL CAPS headings.
        cleanedTextToCheck = cleanedTextToCheck.replace( '’S', "'s" ).replace( "'S", "'s" )
    elif versionAbbreviation == 'LEB':
        cleanedTextToCheck =  ( cleanedTextToCheck
                        .replace( '⌊', '' ).replace( '⌋', '' ) # Floor brackets ('idioms' from LEB)
                        .replace( '〚', '' ).replace( '〛', '' ) # White square brackets (from LEB)
                        )

    # Now tidy-up any USFM stuff                    )
    # for fieldName in USFM_CLOSED_FIELDS_TO_COMPLETELY_REMOVED:
    #     regex = re.compile( f'\\\\{fieldName}.+?\\\\{fieldName}\\*')
    #     cleanedText, numSubs = regex.subn( '', cleanedText )
    #     assert f'\\{fieldName}' not in cleanedText

    # cleanedText =  ( cleanedText
    #                 .replace( '\\f ', ' \\f ' ).replace( '\\x ', ' \\x ' )
    #                 .replace( '\\fr ', '###' ).replace( '\\xo ', '###' )
    #                 .replace( '\\x*', ' ' ).replace( '\\f*', ' ' ).replace( '\\fig*', ' ' )
    #                 .replace( '\\add*', '' )
    #                 .replace( '\\jmp ', ' \\jmp ' )
    #                 )

    # Final Bible clean-ups
    #   (Easier to remove these known-to-be-correct words here, rather than to handle them later)
    thingsToReallyDelete = ['(s)','[s]', # Handle optional -es endings per word below.
                            '(m)', '(f)', '(ms)', '(fs)',
                            '(sg)','(pl)',
                            '(aj)', '(n)', '(v)',
                            '(exc)', # in T4T MAT
                            'foreign(er)',
                            ]
    for thingToReallyDelete in thingsToReallyDelete:
        cleanedTextToCheck = cleanedTextToCheck.replace( thingToReallyDelete, '' )
    for wordToDelete in PREAPPROVED_WORDS_TO_REMOVE:
        cleanedTextToCheck = cleanedTextToCheck.replace( wordToDelete, 'ReMoV' ) # If we really delete them, then our repeated words check does weird things
    # Hyphenated compounds (e.g., Esar-haddon, Beth-shemites) are checked as whole words,
    #   so an unlisted compound is reported and marked in full, not as an unhelpful fragment.
    # Only hyphens that don't join two word characters (doubled, spaced, or dangling) separate words.
    cleanedTextToCheck = DASH_HYPHEN_REGEX.sub( ' ', cleanedTextToCheck ).replace( '  ', ' ' )

    if versionAbbreviation in ('Luth','ClVg'):
        cleanedTextToCheck = cleanedTextToCheck.replace( '_', ' ' ) # Things like 'he_said'

    cleanedTextToCheck = cleanedTextToCheck.strip().replace( '  ', ' ' )
    # vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    About to check spelling of '{cleanedText}' …" )
    def _truncate_for_display( text:str, target_word:str, before:int=50, after:int=35 ) -> str:
        if len( text ) <= 100:
            return text
        idx = text.find( target_word )
        if idx == -1:
            idx = max( 0, len( text ) // 2 - 10 )
        start = max( 0, idx - before )
        end = min( len( text ), idx + len( target_word ) + after )
        prefix = '…' if start > 0 else ''
        suffix = '…' if end < len( text ) else ''
        return f'{prefix}{text[start:end]}{suffix}'
    # end of _truncate_for_display

    adjWords = cleanedTextToCheck.split( ' ' )

    for word in adjWords:
        if not word: continue

        # Retain the printed stem for error reports and HTML marking, but check
        # furi(es)/furi[es], loyalti(es), etc. against furies, loyalties, etc.
        hasMarkedIesPlural = 'i(es)' in word or 'i[es]' in word
        word = word.replace( '(es)', '' ).replace( '[es]', '' )
        if not word: continue

        if word in ('◙','…','…◙','◘'): continue # Untranslated or not-yet-translated verse
        if word[0]=='v' and '.' in word and word[1].isdigit() and word[-1].isdigit(): continue # It seems to be a version number, e.g., 'v1.04'
        # if word.startswith( '###' ): continue # it's an fr or xo field BUT COMMENTED OUT ABOVE
        # if 'ā' in word or 'ē' in word or 'ī' in word or 'ō' in word or 'ū' in word: continue # It's a transliteration
        # if 'Ā' in word or 'Ē' in word or 'Ī' in word or 'Ō' in word or 'Ū' in word: continue # It's a transliteration
        # if 'ⱪ' in word or 'ʦ' in word or 'ʸ' in word: continue # It's a transliteration
        # if 'ⱪ' in word or 'Ē' in word or 'Ī' in word or 'Ş' in word or 'Ū' in word: continue # It's a transliteration
        # if 'ₐ' in word or 'ₑ' in word or 'ₒ' in word: continue # It's a transliteration
        # if 'ˊ' in word or 'XXX' in word: continue # It's a transliteration
        for _x in range( 2 ):
            # We can have nested punctuation, especially at the end of a sentence
            while word.startswith('‘') or word.startswith('“') or word.startswith("'") or word.startswith('"') \
            or word.startswith('(')  or word.startswith('['):
                word = word[1:]
            while word.endswith('.') or word.endswith(',') \
                or word.endswith('’') or word.endswith('”') or word.endswith("'") or word.endswith('"') \
                or word.endswith('?') or word.endswith('!') \
                or word.endswith(':') or word.endswith(';') \
                or word.endswith(')') or word.endswith(']') \
                or word.endswith('…'):
                    word = word[:-1]
            if not word: break

            # Remove \add markers
            if word[0] == '?': # This one can precede the others
                word = word[1:]
            if word[0] in '+<=>#@*^&≈?≡':
                word = word[1:]
            if not word: break

            # Get rid of possessives (using straight apostrophe ')
            if word.endswith("'"): word = word[:-1]
            elif word.endswith("'s"): word = word[:-2]
        if not word: continue
        if '¦' in word:
            assert word.count( '¦' ) == 1, f"{word=} @ {location}"
            word, number = word.split( '¦', 1 )
            assert all( part.isdigit() for part in number.split( '+' ) ), f"'{word}¦{number}' from '{HTMLTextToCheck}' @ {location}"
        # Get rid of possessives (using straight apostrophe ')
        if word.endswith("'"): word = word[:-1]
        elif word.endswith("'s"): word = word[:-2]
        if not word: continue
        if word[0].isdigit(): continue # Probably a ior or fr or xo reference
        if word.startswith('v') and word[1:].isdigit(): continue # Inline verse reference, e.g., v7.
        if state.BibleLanguages[versionAbbreviation].startswith('EN') and _is_hebrew_or_greek_word(word):
            continue

        if versionAbbreviation == 'Luth': TOTAL_GERMAN_WORDS_CHECKED_COUNT += 1
        elif versionAbbreviation == 'ClVg': TOTAL_LATIN_WORDS_CHECKED_COUNT += 1
        else: TOTAL_ENGLISH_WORDS_CHECKED_COUNT += 1
        dictionaryWord = f'{word}es' if hasMarkedIesPlural and word.endswith('i') else word
        # LSV capitalises whole headings and inscriptions. Validate their spelling
        # as ordinary words or proper names, retaining the original for reports/HTML.
        # NOTE: 'netser', 'Natsaret', 'natsrat' all come from the footnote in OET-RV Mat 2:23
        if dictionaryWord not in wordSet and f'{dictionaryWord[0].lower()}{dictionaryWord[1:]}' not in wordSet \
                and not ('-' in dictionaryWord and _title_case_compound_is_known( dictionaryWord, wordSet )) \
                and not _respelt_name_or_numeral_is_known( dictionaryWord, versionAbbreviation, wordSet ) \
                and not (versionAbbreviation == 'OET-RV' and dictionaryWord in ('alef', 'beyt',
                                                                                'alamot', 'gitit', 'Mahalat-Le’annot',
                                                                                'seraf','serafs', 'tōlədōt',
                                                                                'netser','Natsaret','natsrat',
                                                                                'modern-English', '😀', )) \
                and not (versionAbbreviation == 'LSV' and dictionaryWord.isupper()
                and (dictionaryWord.lower() in wordSet or dictionaryWord.capitalize() in wordSet)):
            cleanedTextToDisplay = originalHTMLTextForDebugging.replace('span class="ft">','').replace('<span class="fk">','').replace('</span>','') \
                                                            .replace('<a title="Return to text" href="#C','') \
                                                            .replace('<hr class="line-before-footnotes">','') \
                                                            .replace('<p class="fn" id="fn','').replace('<span class="fnRef">','') \
                                                            .replace('</p>\n</div><!--footnotes-->','')
            if versionAbbreviation not in ('Luth','ClVg'): # native or modernised English
                cleanedTextToDisplay = cleanedTextToDisplay.replace('<span class="LEB_verseTextChunk">','').replace('<span class="Wycl_verseTextChunk">','')
                if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
                    vPrint( 'Normal' if (word.upper()==word and (versionAbbreviation not in ('LSV','OET-LV'))
                                or (word in ('s',
                                       ) and 'PSA' not in location ) # coz Wycl versification doesn't usually match anyway
                                or 'twas' in word )
                            and word not in ('OK','NOT','SURE','TOO','LITERAL')
                        # else 'Info', DEBUGGING_THIS_MODULE, f'''  '{word}' ({wordSetName}) IS SUSPECT @ {location}\nfrom {originalHTMLTextForDebugging=}\nfrom {cleanedTextToDisplay=}\nwhich gave {cleanedTextToCheck=}''' )
                        else 'Info', DEBUGGING_THIS_MODULE, f'''  '{word}' ({wordSetName}) IS SUSPECT @ {location}\n      from {cleanedTextToDisplay=}\n      which gave cleanedTextToCheck={_truncate_for_display(cleanedTextToCheck,word)}''' )
            else: # Luth or ClVg
                cleanedTextToDisplay = cleanedTextToDisplay.replace('<span class="ClVg_verseTextChunk">','').replace('<div id="footnotesClVg" class="footnotes">\n','').replace('  ',' ').replace(' ',' ')
                if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
                    vPrint( 'Normal' if word.upper()==word
                           or word in ( #  \d{1,3}\), \(
                                    'an','Arche','arg','aß','Bart','Bild','bis','bittern', 'Chor', 'wir','dem','des','Du','du',
                                        'für', 'Gabe', 'hin','heb','hub','ich','ist','ja','alle','las','lag','litt',
                                    'one)r','one)n','ones)r','ones)s','ones)n','one)s',
                                    'ach','alt','dran','ende','irrig','hing','weh','du','Raube','Raub','sie','Tal','tue','fiel','sehe',
                                    'Mal','mal','milde','mit','Mord','Natur','nun','nur',
                                    'rede','kam','Korb','ward','Rat','Rede','messen','Mose','ging','Halle','und','ster','streng','töte','tun','von','wer','zu','zwo',

                                    'abs','actio', 'adultera','agi', 'aliena', 'ambit','ambitio','amputa', 'anima','antiqui','apprehendi', 'argui','ascendi','attende','audi', 'aversio',
                                    'beati','bene','beneficia','bos',
                                    'ca','calami','capti',       'celebrat','centurio',     'Christi',      'circumcisio','cis',        'cognitio','cogniti','complet',
                                            'commemorat','communio','competit',
                                            'conclusi', 'confessio','confusi','confusio','congregati','congregatio','conjuncti','consecrat','consecrati','considerat','consolati','consolatio',
                                                'constituti','contaminat','contra','contriti','conversa','conversi','conversio','converti',
                                            'cor','correcti','correctio',
                                        'creat','creati','credi','credit','cruci',        'cultu','cum','cura','curat',
                                    'dari','dat','dedi','deduc','dei','dem','designat','desolati','det','determinat','devoti','devotio',
                                        'diaboli','disco','digni','discretio','dissipati','distincti','distinctio','divisi','dom','domi','domina','dona',
                                    'ecclesia','ecclesias','editio','ei', 'electi', 'emissa', 'enumerat','esca','evangelica', 'exalta','exaltat','exaltatio','exclamat','expiat','extensio',
                                    'fac','falli', 'fel', 'figura','Finis','finis','fornicati','fornicatio','forti','fugit','fur',     'generat','generatio',     'hac','hellor','hoc','humili','humiliati',
                                    'ibi', 'illum','illuminat','illuminati','illuminatio', 'ima','impie', 'infirmi','inscriptio','insinuat','instructi',
                                        'indignati','intellige','intelligi','intentio','introduc','inventi','invoca','invocat','invocatio','irritat','Isaia','iter','Ite',
                                    'ja','jus','Justi','justi','justis','justificat',     'legi','legis','leve','Leva','liberatio','liberati','liberato','liberat','libera','liber','locus','luna','lux',
                                    'magis','magnifice','magni', 'mane','manifeste','manu', 'mari','mater','materia',
                                        'media','medici','memor','memoria','menstrua','mens','menti','mentio',       'mira','misera','miseri',       'mora','moretri','mortali','morti', 'mysterio',
                                    'nam','narrat','nati','natu','natura','ne','nece', 'nota','Nota',     'ob','obsessi', 'occasio', 'offen','omnis','operatio','opinio','ora','ori',
                                    'passi','pater','patria','patri','pede','pedes','perpetua','perfecti','persecuti','persecutio',
                                        'pinna','pio','plura','polluti','portio','prope','propitiatio','provocat', 'psalmi','psalmis', 'publica',
                                    'questio','qui',        'rea','redempti','referri','rege','regi','regio','regula','remun','remunerat','rei','repente','reprobat','ros',
                                    'salva','salvat','salvati','sanctifi','sanctificati',   'scandali',
                                        'securi','separat','separati','seu','serva','servit','sex','sexta',
                                        'si','signi','simplici','sit','sol','soli','solem','stat','statu', 'subjecti','summo','superstitio',
                                    'tempora','Tod','tradit','traditi','traditio','transito','transmigratio','tres','tribulatio','tributa','trium','tu','tua','tuam','turba',
                                    'usu',      'valle','vani','varie','vas', 'venerat', 'victi','vis','visita','visitat','visitatio','vita', 'Voca','voca',
                                    'l','nos','ut','rethey',
                                    )
                        else 'Info', DEBUGGING_THIS_MODULE, f'''  '{word}' IS SUSPECT @ {location}\n      from {cleanedTextToDisplay=}\n      which gave cleanedTextToCheck={_truncate_for_display(cleanedTextToCheck,word)}''' )
            if versionAbbreviation == 'Luth':
                # if word=='alle': print( f"\n\nLUTH 'alle' from {originalHTMLTextForDebugging}\n{HTMLTextToCheck=}\n{cleanedTextToCheck=}\n{cleanedTextToDisplay}\n" )
                BAD_GERMAN_WORD_SET.add( word )
                BAD_GERMAN_WORD_LIST.append( (word,location) )
                BAD_GERMAN_COUNTS[word] += 1
                TOTAL_GERMAN_MISSPELLING_COUNT += 1
                if len( textPositions := _displayedTextPositions( checkedHTMLText, word ) ) == 1:
                    # print( f"MARKING {versionAbbreviation} {word=} in {ref} {checkedHTMLText=}" )
                    checkedHTMLText = _markWordAt( checkedHTMLText, word, textPositions[0], 'Possible misspelt or untranslated word', 'spelling' )
            elif versionAbbreviation == 'ClVg':
                BAD_LATIN_WORD_SET.add( word )
                BAD_LATIN_WORD_LIST.append( (word,location) )
                BAD_LATIN_COUNTS[word] += 1
                TOTAL_LATIN_MISSPELLING_COUNT += 1
                if len( textPositions := _displayedTextPositions( checkedHTMLText, word ) ) == 1:
                    # print( f"MARKING {versionAbbreviation} {word=} in {ref} {checkedHTMLText=}" )
                    checkedHTMLText = _markWordAt( checkedHTMLText, word, textPositions[0], 'Possible misspelt or untranslated word', 'spelling' )
            else: # assume it's English
                BAD_ENGLISH_WORD_SET.add( word )
                BAD_ENGLISH_WORD_LIST.append( (word,location) )
                BAD_ENGLISH_COUNTS[word] += 1
                TOTAL_ENGLISH_MISSPELLING_COUNT += 1
                if versionAbbreviation not in ('KJB-1611',) \
                or bos_books_codes_py.is_deuterocanon_nr(BBB): # We don't do this coz for KJB-1611 (except Apocrypha) it messes up later addition of hilites
                    textPositions = _displayedTextPositions( checkedHTMLText, word )
                    if len(textPositions) == 1 \
                    or (versionAbbreviation=='OET-RV' and len(textPositions)==2 and len(word)>4): # The OET-RV text has footnotes included
                        # We want to be certain to replace the word in the actual footnote text, not in the caller popup (so take the last one)
                        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 3:
                            dPrint( 'Info', DEBUGGING_THIS_MODULE, f"MARKING {versionAbbreviation} {word=} in {ref} {checkedHTMLText=}" )
                        checkedHTMLText = _markWordAt( checkedHTMLText, word, textPositions[-1], 'Possible misspelt word', 'spelling' )
            MISPELLING_VERSION_REF_DICT[versionAbbreviation].append( (word,ref) ) # We can save these to disk later
    for word in repeatedWords:
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
            vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"    Possible duplicated {word=} @ {location}" )
        dupWord = f'{word} {word}'
        if versionAbbreviation == 'Luth':
            BAD_GERMAN_WORD_SET.add( dupWord )
            BAD_GERMAN_WORD_LIST.append( (dupWord,location) )
        elif versionAbbreviation == 'ClVg':
            BAD_LATIN_WORD_SET.add( dupWord )
            BAD_LATIN_WORD_LIST.append( (dupWord,location) )
        else: # assume it's English
            BAD_ENGLISH_WORD_SET.add( dupWord )
            BAD_ENGLISH_WORD_LIST.append( (dupWord,location) )
        if checkedHTMLText.count( word ) == 2:
            if versionAbbreviation not in ('KJB-1611',): # We don't do yet this coz it messes up later addition of hilites
                if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 3:
                    dPrint( 'Info', DEBUGGING_THIS_MODULE, f"MARKING {versionAbbreviation} {word=} in {ref} {checkedHTMLText=}" )
                checkedHTMLText = checkedHTMLText.replace( word, f'<span title="Possible duplicated word" class="duplicate">{word}</span>', 2 )

    return checkedHTMLText
# end of spellCheckEnglish.spellCheckAndMarkHTMLText


def collectSpellCheckResults() -> tuple:
    """
    Snapshot all our accumulated spell-check results so that they can be
        transferred from a forked child process back to the parent process.
    """
    return ( MISPELLING_VERSION_REF_DICT,
                BAD_ENGLISH_WORD_LIST, BAD_ENGLISH_WORD_SET, BAD_ENGLISH_COUNTS,
                TOTAL_ENGLISH_WORDS_CHECKED_COUNT, TOTAL_ENGLISH_MISSPELLING_COUNT,
                BAD_GERMAN_WORD_LIST, BAD_GERMAN_WORD_SET, BAD_GERMAN_COUNTS,
                TOTAL_GERMAN_WORDS_CHECKED_COUNT, TOTAL_GERMAN_MISSPELLING_COUNT,
                BAD_LATIN_WORD_LIST, BAD_LATIN_WORD_SET, BAD_LATIN_COUNTS,
                TOTAL_LATIN_WORDS_CHECKED_COUNT, TOTAL_LATIN_MISSPELLING_COUNT )
# end of spellCheckEnglish.collectSpellCheckResults


def mergeSpellCheckResults( collectedResults ) -> None:
    """
    Merge the results collected by one (or more) child processes into this process' accumulators.

        NOTE: The results are merged in pool.map order which preserves the sequential processing order.
    """
    global TOTAL_ENGLISH_WORDS_CHECKED_COUNT, TOTAL_ENGLISH_MISSPELLING_COUNT, \
            TOTAL_GERMAN_WORDS_CHECKED_COUNT, TOTAL_GERMAN_MISSPELLING_COUNT, \
            TOTAL_LATIN_WORDS_CHECKED_COUNT, TOTAL_LATIN_MISSPELLING_COUNT
    ( collectedMispellingVersionRefDict,
        collectedBadEnglishWordList, collectedBadEnglishWordSet, collectedBadEnglishCounts,
        collectedTotalEnglishWordsCheckedCount, collectedTotalEnglishMisspellingCount,
        collectedBadGermanWordList, collectedBadGermanWordSet, collectedBadGermanCounts,
        collectedTotalGermanWordsCheckedCount, collectedTotalGermanMisspellingCount,
        collectedBadLatinWordList, collectedBadLatinWordSet, collectedBadLatinCounts,
        collectedTotalLatinWordsCheckedCount, collectedTotalLatinMisspellingCount ) = collectedResults

    for versionAbbreviation,collectedMispellings in collectedMispellingVersionRefDict.items():
        MISPELLING_VERSION_REF_DICT[versionAbbreviation].extend( collectedMispellings )

    BAD_ENGLISH_WORD_LIST.extend( collectedBadEnglishWordList )
    BAD_ENGLISH_WORD_SET.update( collectedBadEnglishWordSet )
    for word,count in collectedBadEnglishCounts.items(): BAD_ENGLISH_COUNTS[word] += count
    TOTAL_ENGLISH_WORDS_CHECKED_COUNT += collectedTotalEnglishWordsCheckedCount
    TOTAL_ENGLISH_MISSPELLING_COUNT += collectedTotalEnglishMisspellingCount

    if collectedTotalGermanWordsCheckedCount or collectedTotalGermanMisspellingCount:
        BAD_GERMAN_WORD_LIST.extend( collectedBadGermanWordList )
        BAD_GERMAN_WORD_SET.update( collectedBadGermanWordSet )
        for word,count in collectedBadGermanCounts.items(): BAD_GERMAN_COUNTS[word] += count
        TOTAL_GERMAN_WORDS_CHECKED_COUNT += collectedTotalGermanWordsCheckedCount
        TOTAL_GERMAN_MISSPELLING_COUNT += collectedTotalGermanMisspellingCount

    if collectedTotalLatinWordsCheckedCount or collectedTotalLatinMisspellingCount:
        BAD_LATIN_WORD_LIST.extend( collectedBadLatinWordList )
        BAD_LATIN_WORD_SET.update( collectedBadLatinWordSet )
        for word,count in collectedBadLatinCounts.items(): BAD_LATIN_COUNTS[word] += count
        TOTAL_LATIN_WORDS_CHECKED_COUNT += collectedTotalLatinWordsCheckedCount
        TOTAL_LATIN_MISSPELLING_COUNT += collectedTotalLatinMisspellingCount
# end of spellCheckEnglish.mergeSpellCheckResults


def printSpellCheckSummary( state ) -> None:
    """
    Prints some summary results
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, "\n\nSpell-check results:" )

    ethSet = set()
    for versionAbbreviation in MISPELLING_VERSION_REF_DICT:
        if versionAbbreviation not in ('Luth','ClVg'):
            for word,_ref in MISPELLING_VERSION_REF_DICT[versionAbbreviation]:
                if word.endswith( 'eth' ) or word.endswith( 'est' ):
                    ethSet.add( word )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 3:
        vPrint( 'Info', DEBUGGING_THIS_MODULE, f"  ALL English -eth or -est misspelt words: ({len(ethSet):,}) {sorted(ethSet)}\n" )

    # BAD_*_WORD_LIST/SET include possible repeated pairs as well as spelling
    # errors. Keep that collection format for multiprocessing, but do not mix
    # the two categories in the spelling totals, unique counts, or percentages.
    for language, checkedCount, misspellingCount, wordCounts, reports, reportedWords in (
            ('ENGLISH', TOTAL_ENGLISH_WORDS_CHECKED_COUNT, TOTAL_ENGLISH_MISSPELLING_COUNT,
             BAD_ENGLISH_COUNTS, BAD_ENGLISH_WORD_LIST, BAD_ENGLISH_WORD_SET),
            ('GERMAN', TOTAL_GERMAN_WORDS_CHECKED_COUNT, TOTAL_GERMAN_MISSPELLING_COUNT,
             BAD_GERMAN_COUNTS, BAD_GERMAN_WORD_LIST, BAD_GERMAN_WORD_SET),
            ('LATIN', TOTAL_LATIN_WORDS_CHECKED_COUNT, TOTAL_LATIN_MISSPELLING_COUNT,
             BAD_LATIN_COUNTS, BAD_LATIN_WORD_LIST, BAD_LATIN_WORD_SET)):
        if not checkedCount:
            continue
        percent = misspellingCount * 100 / checkedCount
        percentageText = '<0.01%' if 0 < percent < 0.01 else f'{percent:.2f}%'
        orderedWords = [word for word in sorted(wordCounts, key=wordCounts.get, reverse=True)
                        if not word.startswith('⟦')] # Still counted, but OET-LV bracketed unresolved Greek words would swamp the display
        wordsToShow = [(word, wordCounts[word]) for word in orderedWords if word.islower()][:14 if language=='ENGLISH' else 13]
        if language=='GERMAN' and len(wordsToShow) < 12: # Include capitals, which can be ordinary German nouns.
            wordsToShow = [(word, wordCounts[word]) for word in orderedWords
                          if word not in ('Tsevaot','Yeremia','Yohannes','Yoyakims')][:13]
        repeatedCount = len(reports) - misspellingCount
        repeatedWords = reportedWords.difference(wordCounts)
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  TOTAL {language} WORDS CHECKED = {checkedCount:,} BAD_{language} WORDS {misspellingCount:,} = {percentageText} ({len(wordCounts):,} unique){f': {sorted(wordCounts)}' if BibleOrgSysGlobals.verbosityLevel>2 else ''}" )
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    TOTAL BAD {language} WORDS = {misspellingCount:,} WORST {language} WORDS {wordsToShow}" )
            if repeatedCount:
                vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    POSSIBLE REPEATED {language} WORDS = {repeatedCount:,} ({len(repeatedWords):,} unique pairs){f': {sorted(repeatedWords)}' if BibleOrgSysGlobals.verbosityLevel>2 else ''}" )

    # for versionAbbreviation in ('OET-RV'Hebrew words index,): # Just out of curiousity # ,'OET-LV', 'ULT','UST'
    #     print( f"\n{versionAbbreviation} [Using {state.BibleLanguages[versionAbbreviation]} dictionary] ({len(MISPELLING_VERSION_REF_DICT[versionAbbreviation]):,}) {MISPELLING_VERSION_REF_DICT[versionAbbreviation]}\n")

    for versionAbbreviation in ('OET-RV','OET-LV', 'KJB-1611'): # Just out of curiousity # 'ULT','UST', 'BSB', 'Wycl'
        badDict = defaultdict(int)
        for word,_ref in MISPELLING_VERSION_REF_DICT[versionAbbreviation]:
            badDict[word] += 1
        sortedDict = sorted( badDict.items(), key=lambda item: item[1], reverse=True )
        # OET-LV bracketed unresolved Greek words (e.g., ⟦πτωχοῦ⟧) are still counted, but would swamp the display
        displayableDict = [wordCountTuple for wordCountTuple in sortedDict
                           if not (versionAbbreviation == 'OET-LV' and wordCountTuple[0].startswith('⟦'))]
        NUM_TO_DISPLAY = 40
        displayList = [wordCountTuple for wordCountTuple in displayableDict if wordCountTuple[0].islower() and (wordCountTuple[1]>(len(sortedDict)//20) or len(sortedDict)<NUM_TO_DISPLAY)][:NUM_TO_DISPLAY]
        displayedWords = {word for word,_count in displayList}
        displayList += [wordCountTuple for wordCountTuple in displayableDict if wordCountTuple[0] not in displayedWords][:NUM_TO_DISPLAY-len(displayList)]
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"\n{versionAbbreviation} (using {state.BibleLanguages[versionAbbreviation]} dictionary) from {len(MISPELLING_VERSION_REF_DICT[versionAbbreviation]):,} refs got {len(sortedDict):,} unique words (showing {len(displayList):,}{f', not showing {len(sortedDict)-len(displayableDict):,} ⟦Greek⟧ words' if len(displayableDict)<len(sortedDict) else ''}): {displayList}\n")

    totalWordsWithRef = 0
    for versionAbbreviation in MISPELLING_VERSION_REF_DICT:
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    {versionAbbreviation} misspelt words (with references) = {len(MISPELLING_VERSION_REF_DICT[versionAbbreviation]):,}" )
        totalWordsWithRef += len( MISPELLING_VERSION_REF_DICT[versionAbbreviation] )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  TOTAL misspelt words (with references) = {totalWordsWithRef:,}" )
# end of spellCheckEnglish.printSpellCheckSummary()


if __name__ == '__main__':
    from multiprocessing import set_start_method, freeze_support
    from settings import state

    set_start_method('fork') # The default was changed on POSIX systems from 'fork' to 'forkserver' in Python3.14
    freeze_support() # Multiprocessing support for frozen Windows executables

    # Configure basic Bible Organisational System (BOS) set-up
    parser = BibleOrgSysGlobals.setup( SHORT_PROGRAM_NAME, PROGRAM_VERSION, LAST_MODIFIED_DATE )
    BibleOrgSysGlobals.addStandardOptionsAndProcess( parser )

    originalHTMLTextForDebugging = '<p class="p">This is a text text paragraf with a badd word in it.</p>'
    HTMLTextToCheck = originalHTMLTextForDebugging
    result = spellCheckAndMarkHTMLText( 'OET-RV', 'MRK_1', HTMLTextToCheck, originalHTMLTextForDebugging, state )
    print( f"{result=}")
    assert result == '<p class="p">This is a <span title="Possible duplicated word" class="duplicate">text</span> <span title="Possible duplicated word" class="duplicate">text</span> <span title="Possible misspelt word" class="spelling">paragraf</span> with a <span title="Possible misspelt word" class="spelling">badd</span> word in it.</p>'

    BibleOrgSysGlobals.closedown( PROGRAM_NAME, PROGRAM_VERSION )
# end of spellCheckEnglish.py
