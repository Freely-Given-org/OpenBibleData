#!/usr/bin/env -S uv run
# -\*- coding: utf-8 -\*-
# SPDX-FileCopyrightText: © 2023 Robert Hunt <Freely.Given.org+OBD@gmail.com>
# SPDX-License-Identifier: CC0-1.0
#
# createOETReferencePages.py
#
# Module handling OpenBibleData createOETReferencePages functions
#
# Copyright (C) 2023-2026 Robert Hunt
# Author: Robert Hunt <Freely.Given.org+OBD@gmail.com>
# This source code is marked with CC0 1.0 Universal.
#    To view a copy of this license, visit http://creativecommons.org

"""
Module handling createOETReferencePages functions.

createOETReferencePages( level:int, outputFolderPath:Path, state:State ) -> bool
preprocessGreekWordsLemmasGlosses( BBBSelection:str|list[str]], state ) -> bool
preprocessHebrewWordsLemmasGlosses( BBBSelection:str|list[str]], state ) -> bool
formatNTSpansGlossWords( glossWords:str ) -> str
formatNTContextSpansOETGlossWords( rowNum:int, state:State ) -> str
get_OET_LV_verse_HTML( level:int, ref:str, state:State ) -> str
get_OET_RV_verse_HTML( level:int, ref:str, state:State ) -> str
create_Hebrew_word_pages( level:int, outputFolderPath:Path, state:State ) -> None
create_Hebrew_lemma_pages( level:int, outputFolderPath:Path, state:State ) -> None
create_Greek_word_pages( level:int, outputFolderPath:Path, state:State ) -> None
create_Greek_lemma_pages( level:int, outputFolderPath:Path, state:State ) -> None
create_person_pages( level:int, outputFolderPath:Path, state:State ) -> int
create_location_pages( level:int, outputFolderPath:Path, state:State ) -> int
livenMD( level:int, mdText:str ) -> str
removeHebrewVowelPointing( text:str, removeMetegOrSiluq=True ) -> str
briefDemo() -> None
fullDemo() -> None
main calls fullDemo()


CHANGELOG:
    2023-07-30 Show first 40 word & lemma entries even if there's over 100 (didn't use to display any of them)
    2023-08-15 Remove '····' off front of displayed morphology field (if it's there)
                and put ‘typographic quotes’ around glosses
    2023-08-30 Add nomina sacra to word pages
    2023-10-09 Add role letter to word pages
    2023-10-13 For single-use Greek words, append a note if it's also the only use of that lemma.
    2023-10-16 Add other Greek words with similar glosses
    2023-12-31 Appended a key to word and lemma pages with roles and morphology abbreviations
    2024-01-03 Added other Greek lemmas with similar glosses
    2024-02-06 Remove some of the unnecessary static text on word and lemma pages
    2024-03-22 Add OT Hebrew word and lemma pages
    2024-04-23 Use ref for Heb and Grk word page filenames (instead of row number)
    2024-05-27 Try adding word connections for Hebrew roots
    2024-06-03 In test mode, only make connected lemma pages for Heb/Grk words used
    2024-06-19 Remove notes and segs from Hebrew words indexes
    2024-09-30 Started adding some Bible stats
    2025-01-13 Tried but failed at multi-processing (state was too large to pickle)
    2025-01-15 Handle revised NT morphology fields with middle dots instead of periods
    2025-02-06 Put "Aramaic" on Hebrew word pages (instead of just 'A') and improve rowTypeField for others as well
    2025-02-16 Handle changed characters for glossHelper (was /word/ now ˓word˒)
    2025-03-11 Put more glosses on Hebrew word pages
    2025-03-15 Start making our own Strong's pages
    2025-06-18 Fix OT person/place links (from tags) which weren't being displayed on the Hebrew word pages
    2025-10-29 Include kingdom page index in reference index
    2026-02-10 Updated to SR/VLT v3
    2026-02-14 Tried to fix some bugs in prev/next for Hebrew lemma links
    2026-03-01 Added IMPORTANT people index
    2026-03-17 Fixed some bugs in prev/next for Hebrew lemma links and others
    2026-03-21 Added OET LV and RV verses to lexicon word and lemma pages
    2026-03-24 Added OET LV and RV verses to Hebrew and Greek Strong's pages
    2026-04-13 Added frequency counts for glosses in word pages and NT lemma pages
    2026-06-24 Don't exclude the current verse from Hebrew & Greek word & lemma page example & verse lines
    2026-08-10 Added UHG and UGG
    2026-08-22 Import convertVerseEntryListToHtml directly from openbibledata_rust (convert.py deleted)
    2026-08-22 Revived Hebrew word page multiprocessing using an explicit 'fork' context
                (Python 3.14 changed the default start method to forkserver, which can't inherit
                our huge module-level state; forked children share it copy-on-write instead).
                Workers now return used Strong's numbers / lemmas so the parent can merge them
                into state (child mutations would be lost); broken small_state hack and the
                stale-variable results loop removed.
    2026-08-23 Extended the fork-context multiprocessing to Hebrew lemma pages (the slowest
                reference-page family): the per-lemma loop body was extracted into a standalone
                create_Hebrew_lemma_page() (with the makeHebrewLemmaHTML closure hoisted to a
                module-level _make_hebrew_lemma_HTML_segment()), and previous/next lemma links
                are now precomputed once by the parent so forked page builders are independent.
                Also extended it to the Greek word pages (workers return used Strong's numbers /
                lemmas for the parent to merge, like the Hebrew word pages) and the Greek lemma
                pages (tidyGlossOfGreekWord / tidy_Greek_lemma_gloss / getFirstGreekWordNumber /
                makeGreekLemmaHTML hoisted to module level; prev/next precomputed by the parent,
                preserving the original quirk of never linking back to the very first lemma).
    2026-08-23 Extended the fork-context multiprocessing to the Hebrew and Greek Strong's pages
                too: the per-number loop bodies were extracted into create_Hebrew_Strongs_page()
                and create_Greek_Strongs_page(), the identical nested replFunction closures were
                hoisted into one module-level _strongs_ref_repl(), and the bibleLexicon is passed
                to forked children via a module-level _strongsPageBibleLexicon global. Each page
                builder now also returns its index-page entry (if any) so the parent can still
                assemble the Strong's index pages in numeric order.
    2026-08-25 The OETHandlers functions are now imported from the Rust openbibledata_rust module (the Python OETHandlers.py was deleted).
    2026-08-27 Added more links to UGG
                Consolidated OSHB_HEBREW_VERB_STEM_DICT/HEBREW_VERB_TYPE_TABLE (fixed
                'hothpaal' consistency bug, expanded verb stem table to 23 stems with
                UHG pages), added HEBREW_CONJUGATION_TYPE_TABLE, HEBREW_PERSON_TYPE_TABLE,
                HEBREW_GENDER_TYPE_TABLE, HEBREW_PRONOUN_TYPE_TABLE, HEBREW_PARTICLE_TYPE_TABLE,
                HEBREW_SUFFIX_TYPE_TABLE, expanded HEBREW_NOUN_TYPE_TABLE and
                HEBREW_ADJECTIVE_TYPE_TABLE, and updated tidy_Hebrew_morphology to link
                all morphology fields (conjugation type, person, gender, number for all
                PoS types, particle type, suffix type, noun/adj gender+number) to UHG
                grammar pages.
                Also expanded GREEK_ROLE_TYPE_TABLE to all 12 roles (fixed 'propoer_noun'
                typo), added GREEK_MOOD_TYPE_TABLE, GREEK_TENSE_TYPE_TABLE,
                GREEK_VOICE_TYPE_TABLE, GREEK_PERSON_TYPE_TABLE, GREEK_GENDER_TYPE_TABLE,
                GREEK_NUMBER_TYPE_TABLE, and updated create_Greek_word_page inline
                morphology to link mood, tense, voice, person, gender, number to UGG
                grammar pages.
                Also linked the Key section at the bottom of Greek word and lemma pages:
                role letters now link to UGG role pages, and each morphology description
                term (mood, tense, voice, case, gender, number, person) links to its
                corresponding UGG grammar page via _link_greek_morphology_desc_to_grammar_pages().
     2026-09-08 Added form and gloss counts summaries to the Hebrew lemma pages (mirroring the
                Greek lemma pages): new OTLemmaFormsDict/OTLemmaFormsCountDict and
OTLemmaGlossesDict/OTLemmaGlossesCountDict are now populated during
                preprocessHebrewWordsLemmasGlosses (keyed by lemma, unlike the surface-form-keyed
                OTLemmaOETGlossesDict), plus a getFirstHebrewWordNumber() helper.
    2026-09-10 Converted the following per-word helper functions to Rust (openbibledata_rust
                reference_pages module) with byte-identical behaviour: formatNTSpansGlossWords,
                convert_Hebrew_word_gloss_spans, tidy_Hebrew_morphology, tidy_Hebrew_lemma_gloss,
                tidyGlossOfGreekWord, tidy_Greek_lemma_gloss, and _strongs_ref_repl (now the
                livenStrongsRefs call at the two Strong's-page livening sites).  The OSHB_* and
                HEBREW_*_TYPE_TABLE constants are still defined here because createParallelVersePages
                imports six of the OSHB_* dicts, but the Rust module embeds its own copies.
    2026-09-11  Changed formatting of nomina sacra span
    2026-09-15 ESFM word-link livening is now fused (single-pass) into openbibledata_rust.convertVerseEntryListToHtml via its new livenWordLinks kwarg, so the old livenOETWordLinks pre-calls in get_OET_LV_verse_HTML/get_OET_RV_verse_HTML have been removed.
    2026-09-30 Sort all Heb & Grk word & lemma index pages (again???)
    2026-10-01 Ensure that all index pages dispay at #Top
    2026-10-16 Report worker failures promptly via BOS, including abnormal process exits.
    2026-10-23 Explain verse colours and alignment on Hebrew/Greek word and lemma pages,
                bold each example's linked word in the full LV and RV verses, and
                show the selected occurrence even when the example list is truncated.
    2026-10-23 Omit the verse-block separator when punctuation, notes, unused variants,
                or unloaded TEST books have no focused verses.
    2026-10-29 Add native DC chapter word details with independent source and gloss metadata.
    2026-10-30 Link every Hebrew and Greek grammar page to its copyright and licence details.
    2026-10-30 Link BDB citations using their original Hebrew numbering and retain readable XML formatting.
    2026-10-30 Repair reference index, person/place navigation, top anchors and chapter citations.
    2026-10-30 Restore grammar article and section references and validate contents targets.
    2026-10-30 Add mapped OET grammar comparisons, verified word examples and local grammar destinations.
    2026-10-30 Add reciprocal entity links, recorded passages and tagged words; correct swapped Abraham/Joseph references.
    2026-10-30 Connect word, lemma and Strong’s pages to verified lexical resources.
    2026-10-31 Sort Strong’s examples in OET order and link/highlight exact word occurrences.
    2026-10-31 Add complete bounded occurrence lists, form/gloss filters and edition context links.
    2026-10-31 Make indexes searchable, add glosses and dictionary destinations, and link available statistics books.
    2026-11-01 Use occurrence filenames for Greek semantic referent links.
    2026-11-01 Group searchable word spellings with readable occurrences and include DC Greek words.
    2026-11-02 Expand important people, derive alphabetical aliases from the chronological selection,
                and count distinct characters consistently in both indexes.
    2026-11-02 Include names-table OET-RV aliases in all people, important people and location indexes.
    2026-11-02 Move Greek word dictionary links below the main entry, before other uses.
    2026-11-02 Enlarge important-person names and prefer sections for reference-page passage links.
    2026-11-02 Add letter jumps above the important people alphabetical index.
    2026-11-03 Place Strong's related resources after the main entry and correct the possessive spelling.
    2026-11-05 Include passage, word position and available gloss in source-word metadata.
    2026-11-05 Identify Greek and Hebrew lemmas, Strong’s entries and their indexes in search metadata.
      2026-11-05 Describe site resources and navigation pages in their search metadata.
    2026-11-05 Build each grammar article with a single site head and its own heading and summary.
    2026-11-09 Move the Greek word colour key below the focused OET verses, before the companion website note.
    2026-11-10 Move the Hebrew word colour key below the focused OET verses, before the OSHB note.
    2026-11-13 Move the Hebrew and Greek lemma colour keys below the main entry, before related lemmas.
    2026-11-19 Link the UBS flora, fauna, and realia handbooks from the main reference index.
    2026-11-19 Remove the dictionary (and handbook) links line from the top of the reference pages;
                link the additional-book words index from the main reference index instead.
    2026-11-24 Say that word and lemma gloss summaries are from the OET-LV, and add how the OET-RV translates them (and how many occurrences are linked).
    2026-11-26 Head word-form occurrence lists 'All uses (n)' since they include the current word (was 'Other uses (n-1)').
    2026-11-26 List up to 150 (was 100) uses of an identical word form before truncating to the first 50.
    2026-11-26 Likewise list up to 150 (was 100) uses of a Greek or Hebrew lemma before truncating to the first 50.
    2026-11-26 Say 'this word form' rather than 'identical word form' in word-form occurrence headings.
    2026-12-11 Move the UBS dictionary/handbook lines on Hebrew word pages from the top to below the companion-website note (as on Greek word pages).
"""
from pathlib import Path
import os
from collections import defaultdict
import re
import json
import logging
import unicodedata
from time import time
from parallel import runParallelPages
from functools import cache
from xml.sax.saxutils import escape
import docutils.core
from docutils.parsers.rst import roles
from docutils import nodes
from grammarLinks import grammarReferenceRole, expandGrammarContents, addGrammarPassages, localiseGrammarLinks, grammarMorphologyExamples
from referenceEntities import (loadReferenceEntities, entityMetadata, entityRelationships, entityPassages,
                               entityTaggedWords, entityRelatedResources, selectedPassageControls,
                               entityIndexLinks, loadOETRVNameAliases, oetRVNameVariants)
from referencePassages import parseReferenceSelection, referenceCitationLink
from ubsHandbookPages import ubsHandbooksIndexHtml
from referenceIndexes import (referenceIndexLinks,hasDCWordPages,filterableIndex,lemmaIndexLink,strongIndexEntry,
                              glossSummary,statisticsBookLink,transliterateIndexLinks,wordIndexRecord,
                              groupWordIndex,wordIndex,dcWordIndexRecords)
from lexicalLinks import lexicalResourceLinks, lemmaFilename,prepareLexicalAssociations
from referenceOccurrences import (prepareStrongOccurrences,orderedReferences,occurrenceContextLinks,
    createOccurrencePages,occurrenceBrowseLink,wordOccurrenceBrowseLink,lemmaOccurrenceSummary)

import BibleOrgSys.BibleOrgSysGlobals as BibleOrgSysGlobals
from BibleOrgSys.BibleOrgSysGlobals import fnPrint, vPrint, dPrint, BOOKLIST_OT39, BOOKLIST_NT27, BOOKLIST_66
from BibleOrgSys.Reference.BibleVersificationSystems import BibleVersificationSystem
from BibleOrgSys.OriginalLanguages import BibleLexicon
from bible_organisational_system import getPositiveLeadingInt
import bos_books_codes_py

from bible_transliterations import transliterate_Hebrew, transliterate_Greek

from navigation import mapHtmlLinks, referenceHref
from searchText import plainHtml
from pageMetadata import hebrewTableLanguages, lexicalIndexMetadata, lemmaMetadata, metadataBookName, strongsMetadata, wordMetadata
from versification import _mapReference
from grammaticalColours import GREEK_CASE_CLASS_KEY_DICT, HEBREW_CASE_CLASS_KEY_DICT
from BibleOrgSys.Reference.BibleVersificationMappings import MappingStatus, VersificationMappingError
from settings import State, state, CNTR_BOOK_ID_MAP
from html import makeTop, makeBottom, checkHtml, do_OET_LV_HTMLcustomisations, do_OET_RV_HTMLcustomisations
from createSectionPages import findSectionNumber
from oetRVRenderings import loadRVRenderings, rvRenderingsSummaryHtml
import openbibledata_rust
from openbibledata_rust import convertVerseEntryListToHtml, getOETTidyBBB, getOETBookName, getHebrewWordpageFilename, getGreekWordpageFilename, formatNTSpansGlossWords, convertHebrewWordGlossSpans, tidyHebrewMorphology, tidyHebrewLemmaGloss, tidyGlossOfGreekWord, tidyGreekLemmaGloss, livenStrongsRefs, removeHebrewVowelPointing as _removeHebrewVowelPointing, removeHebrewOtherMarks


LAST_MODIFIED_DATE = '2026-11-26' # by RJH
SHORT_PROGRAM_NAME = "createOETReferencePages"
PROGRAM_NAME = "OpenBibleData createOETReferencePages functions"
PROGRAM_VERSION = '1.0.10'
PROGRAM_NAME_VERSION = f'{SHORT_PROGRAM_NAME} v{PROGRAM_VERSION}'

DEBUGGING_THIS_MODULE = False

NEWLINE = '\n'
# TAB = '\t'
NARROW_NON_BREAK_SPACE = ' '


project_folderpath = Path(__file__).parent.parent # Find folders relative to this module
FG_folderpath = project_folderpath.parent # Path to find parallel Freely-Given.org repos
THEOGRAPHIC_INPUT_FOLDER_PATH = FG_folderpath.joinpath( 'Bible_speaker_identification/outsideSources/TheographicBibleData/derivedFiles/' )


IMPORTANT_PEOPLE_CHRONOLOGICAL_LIST = (
    # One entry per character, in approximate narrative chronology, with selected English-numbered passages.
    # Slash-separated names become alphabetical aliases. Qualifiers distinguish namesakes.
    # IDs are explicit Theographic identities, NOT inferred from display names (e.g. Jacob is Israel).
    # An empty ID means that no matching person record exists; the scripture passages remain available.
    # Beginnings and patriarchs. Job's historical setting is uncertain.
    ('Adam', 'Adam', ('GEN_1:26',)),
    ('Havvah/Eve', 'Eve', ('GEN_3:20',)),
    ('Kayin/Cain', 'Cain', ('GEN_4:1',)),
    ('Hevel/Abel', 'Abel', ('GEN_4:2',)),
    ('Seth', 'Seth', ('GEN_4:25',)),
    ('Enoch', 'Enoch', ('GEN_5:21-24','HEB_11:5')),
    ('Methuselah', 'Methuselah', ('GEN_5:25-27',)),
    ('Noah', 'Noah', ('GEN_6:8-9','GEN_9:8-17')),
    ('Shem', 'Shem', ('GEN_9:18-27',)),
    ('Ham', 'Ham', ('GEN_9:18-27',)),
    ('Japheth', 'Japheth', ('GEN_9:18-27',)),
    ('Nimrod', 'Nimrod', ('GEN_10:8-12',)),
    ('Abraham/Abram', 'Abraham', ('GEN_11:26','GEN_12:1-4','GEN_17:5')),
    ('Sarah/Sarai', 'Sarah', ('GEN_11:29','GEN_17:15-16','GEN_21:1-7')),
    ('Lot', 'Lot', ('GEN_11:27',)),
    ('Lot’s wife', '', ('GEN_19:15-26','LUK_17:32')),
    ('Malki-Tsedek/Melchizedek', 'Melchisedec', ('GEN_14:18','PSA_110:4','HEB_5:6','HEB_6:20','HEB_7:1')),
    ('Hagar', 'Hagar', ('GEN_16:1-13',)),
    ('Ishmael', 'Ishmael1', ('GEN_16:15-16','GEN_21:8-21')),
    ('Isaac', 'Isaac', ('GEN_21:1-7','GEN_22:1-14')),
    ('Rebekah', 'Rebekah', ('GEN_24:15-20','GEN_27:5-17')),
    ('Esau', 'Esau', ('GEN_25:24-34',)),
    ('Yakov/Jacob/Israel', 'Israel', ('GEN_25:26','GEN_28:10-17','GEN_32:24-30')),
    ('Laban', 'Laban', ('GEN_29:13-30',)),
    ('Leah', 'Leah', ('GEN_29:16-35',)),
    ('Rachel', 'Rachel', ('GEN_29:9-12','GEN_30:22-24')),
    ('Reuben', 'Reuben', ('GEN_29:32','GEN_37:21-22')),
    ('Simeon (son of Jacob)', 'Simeon', ('GEN_29:33','GEN_34:25-31')),
    ('Levi (son of Jacob)', 'Levi', ('GEN_29:34','GEN_34:25-31')),
    ('Judah (son of Jacob)', 'Judah', ('GEN_29:35','GEN_44:18-34')),
    ('Dinah', 'Dinah', ('GEN_30:21','GEN_34:1-5')),
    ('Yosef/Joseph (one of twelve sons)', 'Joseph', ('GEN_30:24','GEN_30:22','GEN_37:1','JHN_4:5','ACT_7:9','HEB_11:21','REV_7:8')),
    ('Benjamin', 'Benjamin', ('GEN_35:16-18','GEN_44:1-17')),
    ('Tamar (Judah’s daughter-in-law)', 'Tamar1', ('GEN_38:6','GEN_38:24-30')),
    ('Potiphar', 'Potiphar', ('GEN_39:1-6',)),
    ('Pharaoh (in Joseph’s time)', 'Pharaoh2', ('GEN_41:14-40',)),
    ('Ephraim', 'Ephraim', ('GEN_41:52','GEN_48:8-20')),
    ('Manasseh (son of Joseph)', 'Manasseh', ('GEN_41:51','GEN_48:8-20')),
    ('Job', 'Job', ('JOB_1:1-5','JOB_42:1-6')),
    # Exodus, wilderness and entry into Canaan.
    ('Jochebed', 'Jochebed', ('EXO_2:1-3','EXO_6:20')),
    ('Miriam', 'Miriam', ('EXO_15:20-21','NUM_12:1-15')),
    ('Pharaoh’s daughter (who adopted Moses)', 'Daughter_of_Pharaoh', ('EXO_2:5-10',)),
    ('Mosheh/Moses', 'Moses', ('EXO_2:10',)),
    ('Aaron/Aharon', 'Aaron', ('EXO_4:14',)),
    ('Pharaoh (of the Exodus)', 'Pharaoh', ('EXO_5:1-9','EXO_12:29-32')),
    ('Jethro/Reuel', 'Jethro', ('EXO_2:16-21','EXO_18:13-24')),
    ('Zipporah', 'Zipporah', ('EXO_2:21','EXO_4:24-26')),
    ('Yehoshua/Joshua', 'Joshua', ('EXO_17:9',)),
    ('Caleb', 'Caleb', ('NUM_13:30','JOS_14:6-14')),
    ('Korah', 'Korah', ('NUM_16:1-11',)),
    ('Bileam/Balaam', 'Balaam', ('NUM_22:5',)),
    ('Rahab', 'Rahab', ('JOS_2:1-14','JOS_6:22-25')),
    ('Achan', 'Achan', ('JOS_7:1','JOS_7:19-26')),
    # Judges and the beginnings of the monarchy.
    ('Ehud', 'Ehud', ('JDG_3:15-30',)),
    ('Deborah (judge)', 'Deborah', ('JDG_4:4-10',)),
    ('Barak', 'Barak', ('JDG_4:6-16',)),
    ('Jael', 'Jael', ('JDG_4:17-22',)),
    ('Gideon/Jerubbaal', 'Gideon', ('JDG_6:11-24','JDG_7:15-22')),
    ('Jephthah', 'Jephthah', ('JDG_11:1-11','JDG_11:29-40')),
    ('Shimshon/Samson', 'Samson', ('JDG_13:24','HEB_11:32')),
    ('Delilah', 'Delilah', ('JDG_16:4-21',)),
    ('Naomi', 'Naomi', ('RUT_1:2',)),
    ('Rut/Ruth', 'Ruth', ('RUT_1:4','MAT_1:5')),
    ('Boaz', 'Boaz', ('RUT_2:1-12','RUT_4:9-13')),
    ('Hannah', 'Hannah', ('SA1_1:9-20',)),
    ('Eli', 'Eli', ('SA1_1:9-18','SA1_3:1-14')),
    ('Shemuel/Samuel', 'Samuel', ('SA1_1:20',)),
    ('Shaul/Saul (king)', 'Saul', ('SA1_9:1',)),
    ('Jonathan (son of Saul)', 'Jonathan', ('SA1_14:1-14','SA1_18:1-4')),
    ('Abner', 'Abner', ('SA1_14:50','SA2_3:6-21')),
    ('Jesse', 'Jesse', ('SA1_16:1-13',)),
    ('David', 'David', ('SA1_16:1',)),
    ('Goliath', 'Goliath', ('SA1_17:4-11','SA1_17:40-50')),
    ('Michal', 'Michal', ('SA1_18:20-29','SA1_19:11-17')),
    ('Abigail (David’s wife)', 'Abigail', ('SA1_25:14-35',)),
    ('Joab', 'Joab', ('SA2_2:13-17','SA2_18:9-15')),
    ('Natan/Nathan (prophet)', 'Nathan', ('SA2_7:1-17','SA2_12:1-14')),
    ('Mephibosheth (son of Jonathan)', 'Mephibosheth', ('SA2_9:1-13',)),
    ('Bathsheba', 'Bathsheba', ('SA2_11:1-5','KI1_1:15-31')),
    ('Uriah (the Hittite)', 'Uriah', ('SA2_11:6-17',)),
    ('Tamar (David’s daughter)', 'Tamar', ('SA2_13:1-22',)),
    ('Absalom', 'Absalom', ('SA2_15:1-12','SA2_18:9-18')),
    ('Shelomoh/Solomon', 'Solomon', ('SA2_5:14','MAT_6:29','LUK_12:27','ACT_7:47')),
    ('Queen of Sheba', 'Queen_of_Sheba', ('KI1_10:1-13',)),
    # Divided kingdoms and their prophets. The dates of Joel and Obadiah are uncertain.
    ('Rehoboam', 'Rehoboam', ('KI1_12:1-19',)),
    ('Jeroboam (first king of northern Israel)', 'Jeroboam', ('KI1_11:26-40','KI1_12:25-33')),
    ('Ahab', 'Ahab', ('KI1_16:29-33','KI1_21:1-16')),
    ('Jezebel', 'Jezebel', ('KI1_16:31','KI1_21:5-16')),
    ('Eliyyyah/Elijah', 'Elijah', ('KI1_17:1-7','KI1_18:20-40')),
    ('Jehoshaphat (king)', 'Jehoshaphat', ('CH2_20:1-22',)),
    ('Elisha', 'Elisha', ('KI1_19:19-21','KI2_2:9-15')),
    ('Naaman', 'Naaman', ('KI2_5:1-14',)),
    ('Jehu (king)', 'Jehu', ('KI2_9:1-13',)),
    ('Athaliah', 'Athaliah', ('KI2_11:1-16',)),
    ('Joash/Jehoash (king of Judah)', 'Joash3', ('KI2_11:1-12','KI2_12:1-16')),
    ('Yoel/Joel (prophet)', 'Joel14', ('JOL_1:1','JOL_2:28-32')),
    ('Yonah/Jonah', 'Jonah', ('JNA_1:1','KI2_14:25','MAT_12:39','LUK_11:29')),
    ('Amos', 'Amos', ('AMO_1:1','AMO_7:10-17')),
    ('Hoshea/Hosea (prophet)', 'Hosea', ('HOS_1:1-9',)),
    ('Isaiah', 'Isaiah', ('ISA_1:1','ISA_6:1-8')),
    ('Mikah/Micah (prophet)', 'Micah3', ('MIC_1:1','MIC_6:6-8')),
    ('Hezekiah', 'Hezekiah', ('KI2_16:20',)),
    ('Manasseh (king of Judah)', 'Manasseh3', ('KI2_21:1-9','CH2_33:10-17')),
    ('Nahum', 'Nahum', ('NAH_1:1-8',)),
    ('Josiah', 'Josiah', ('KI2_22:1-13','KI2_23:1-3')),
    ('Zefanyah/Zephaniah (prophet)', 'Zephaniah2', ('ZEP_1:1','ZEP_3:14-20')),
    ('Yirmeyah/Jeremiah', 'Jeremiah', ('JER_1:1','CH2_35:25','CH2_36:12','CH2_36:21-22','EZR_1:1','DAN_9:2','MAT_2:17','MAT_16:14','MAT_27:9','HEB_8:8-12')),
    ('Baruch (Jeremiah’s scribe)', 'Baruch', ('JER_36:4-8',)),
    ('Habakkuk', 'Habakkuk', ('HAB_1:1-4','HAB_3:17-19')),
    ('Ovadyah/Obadiah (prophet)', 'Obadiah12', ('OBA_1:1-4',)),
    # Exile and return.
    ('Nebuchadnezzar', 'Nebuchadnezzar', ('DAN_1:1-7','DAN_4:28-37')),
    ('Ezekiel', 'Ezekiel', ('EZE_1:1-3','EZE_2:1-7')),
    ('Daniel/Belteshazzar', 'Daniel', ('DAN_1:6-20','DAN_6:10-23')),
    ('Shadrach/Hananiah', 'Shadrach', ('DAN_1:6-7','DAN_3:16-27')),
    ('Meshach/Mishael', 'Meshach', ('DAN_1:6-7','DAN_3:16-27')),
    ('Abednego/Azariah', 'Azariah', ('DAN_1:6-7','DAN_3:16-27')),
    ('Belshazzar', 'Belshazzar', ('DAN_5:1-9','DAN_5:22-30')),
    ('Darius (the Mede)', 'Darius3', ('DAN_5:31','DAN_6:1-9')),
    ('Cyrus', 'Cyrus', ('EZR_1:1-4',)),
    ('Zerubbabel', 'Zerubbabel', ('EZR_3:8-13','HAG_2:20-23')),
    ('Haggai', 'Haggai', ('HAG_1:1-15',)),
    ('Zekaryah/Zechariah (prophet)', 'Zechariah14', ('ZEC_1:1-6',)),
    ('Ahasuerus/Xerxes', 'Ahasuerus', ('EST_1:1-8',)),
    ('Vashti', 'Vashti', ('EST_1:9-22',)),
    ('Esther/Hadassah', 'Esther', ('EST_2:5-9','EST_4:10-17')),
    ('Mordecai', 'Mordecai', ('EST_2:5-7','EST_6:1-11')),
    ('Haman', 'Haman', ('EST_3:1-6','EST_7:1-10')),
    ('Ezra', 'Ezra', ('EZR_7:1-10','NEH_8:1-8')),
    ('Nehemiah', 'Nehemiah', ('NEH_1:1-11','NEH_2:1-8')),
    ('Malachi', 'Malachi', ('MAL_1:1','MAL_3:1-4')),
    # Jesus's birth and ministry.
    ('Herod (the Great)', 'Herod', ('MAT_2:1-18',)),
    ('Zekaryah/Zechariah (father of John the Baptist)', 'Zacharias', ('LUK_1:5-25',)),
    ('Elizabeth/Elisabeth', 'Elisabeth', ('LUK_1:5-7','LUK_1:39-45')),
    ('Yosef/Joseph (Mary’s husband)', 'Joseph6', ('MAT_1:18-25',)),
    ('Miryam/Mary (mother of Jesus)', 'Mary', ('LUK_1:26-38','LUK_2:1-20')),
    ('Yohan/John (the Baptist)', 'John', ('LUK_1:57-66','MRK_1:1-8')),
    ('Yeshua/Jesus', 'Jesus', ('LUK_2:21',)),
    ('Simeon (at the temple)', 'Simeon2', ('LUK_2:25-35',)),
    ('Anna', 'Anna', ('LUK_2:36-38',)),
    ('Herod (Antipas)', 'Herod_Antipas', ('MRK_6:14-29','LUK_23:6-12')),
    ('Herodias', 'Herodias', ('MRK_6:17-28',)),
    ('Peter/Simon/Cephas (apostle)', 'Simon', ('MAT_4:18-20','MAT_16:13-19','JHN_21:15-19')),
    ('Andrew', 'Andrew', ('JHN_1:40-42','JHN_6:8-9')),
    ('James (son of Zebedee)', 'James', ('MRK_1:19-20','ACT_12:1-2')),
    ('Yohan/John (apostle)', 'John2', ('MRK_1:19','MAT_4:21','JHN_1:35')),
    ('Philip (apostle)', 'Philip1', ('JHN_1:43-46','JHN_14:8-11')),
    ('Bartholomew', 'Bartholomew', ('MAT_10:2-4',)),
    ('Thomas/Didymus', 'Thomas', ('JHN_11:16','JHN_20:24-29')),
    ('Matthew/Levi', 'Matthew', ('MAT_9:9',)),
    ('James (son of Alphaeus)', 'James2', ('MAT_10:2-4',)),
    ('Thaddaeus/Lebbaeus/Judas (son of James)', 'Lebbaeus', ('MAT_10:3','LUK_6:16','JHN_14:22')),
    ('Simon (the Zealot)', 'Simon2', ('LUK_6:12-16',)),
    ('Judas (Iscariot)', 'Judas', ('MAT_26:14-16','MAT_26:47-50')),
    ('Nicodemus', 'Nicodemus', ('JHN_3:1-16','JHN_19:39-42')),
    ('Samaritan woman (at the well)', '', ('JHN_4:7-26',)),
    ('Miryam/Mary (Magdalene)', 'Mary6', ('LUK_8:1-3','JHN_20:1-18')),
    ('Martha', 'Martha', ('LUK_10:38-42','JHN_11:17-27')),
    ('Miryam/Mary (of Bethany)', 'Mary2', ('LUK_10:38-42','JHN_12:1-8')),
    ('Lazarus (from Bethany)', 'Lazarus', ('JHN_11:1','JHN_12:1')),
    ('Jairus', 'Jairus', ('MRK_5:21-24','MRK_5:35-43')),
    ('Bartimaeus', 'Bartimaeus', ('MRK_10:46-52',)),
    ('Zacchaeus', 'Zacchaeus', ('LUK_19:1-10',)),
    ('Lazarus (in parable)', 'Lazarus1', ('LUK_16:19-31',)),
    # Jesus's trial, death and resurrection.
    ('Annas', 'Annas', ('JHN_18:12-24',)),
    ('Caiaphas', 'Caiaphas', ('JHN_11:47-53','MAT_26:57-68')),
    ('Pilate/Pontius Pilate', 'Pontius', ('MAT_27:11-26',)),
    ('Barabbas', 'Barabbas', ('MAT_27:15-26',)),
    ('Simon (of Cyrene)', 'Simon5', ('MRK_15:21',)),
    ('Yosef/Joseph (of Arimathea)', 'Joseph7', ('MAT_27:57-60',)),
    # Early church and apostolic missions.
    ('Matthias', 'Matthias', ('ACT_1:21-26',)),
    ('Barnabas/Yosef', 'Barnabas', ('ACT_4:36','ACT_9:26','ACT_11:22','ACT_13:1','ACT_15:1','CO1_9:6','GAL_2:1','COL_4:10')),
    ('Ananias (husband of Sapphira)', 'Ananias1', ('ACT_5:1-6',)),
    ('Sapphira', 'Sapphira', ('ACT_5:1-11',)),
    ('Gamaliel', 'Gamaliel2', ('ACT_5:34-39',)),
    ('Stephen', 'Stephen', ('ACT_6:8-15','ACT_7:54-60')),
    ('Philip (evangelist)', 'Philip', ('ACT_8:5-8','ACT_8:26-40')),
    ('Simon (the sorcerer)', 'Simon7', ('ACT_8:9-24',)),
    ('Ethiopian eunuch', '', ('ACT_8:26-40',)),
    ('Paul/Saul (apostle)', 'Paul', ('ACT_7:58','ACT_9:1-22','ACT_13:9')),
    ('Ananias (disciple at Damascus)', 'Ananias', ('ACT_9:10-19',)),
    ('Tabitha/Dorcas', 'Dorcas', ('ACT_9:36-42',)),
    ('Cornelius', 'Cornelius', ('ACT_10:1-8','ACT_10:34-48')),
    ('Herod (Agrippa I)', 'Herod_Agrippa_I', ('ACT_12:1-4','ACT_12:20-23')),
    ('Mark/John Mark', 'John4', ('ACT_12:12','ACT_13:5-13','TI2_4:11')),
    ('James (brother of Jesus)', 'James3', ('ACT_15:13-21','GAL_1:19')),
    ('Jude (brother of Jesus)', 'Jude', ('MRK_6:3','JDE_1:1')),
    ('Silas/Silvanus', 'Silas', ('ACT_15:22-32','ACT_16:19-34')),
    ('Timothy/Timotheus', 'Timotheus', ('ACT_16:1-5','TI2_1:5')),
    ('Lydia', 'Lydia', ('ACT_16:14-15','ACT_16:40')),
    ('Luke', 'Luke', ('COL_4:14','TI2_4:11')),
    ('Priscilla/Prisca', 'Priscilla', ('ACT_18:1-3','ACT_18:24-26')),
    ('Aquila', 'Aquila', ('ACT_18:1-3','ACT_18:24-26')),
    ('Apollos', 'Apollos', ('ACT_18:24-28',)),
    ('Titus', 'Titus', ('CO2_8:16-23','TIT_1:4-5')),
    ('Phoebe/Phebe', 'Phebe', ('ROM_16:1-2',)),
    ('Philemon', 'Philemon', ('PHM_1:1-7',)),
    ('Onesimus', 'Onesimus', ('PHM_1:10-18',)),
    ('Felix', 'Felix', ('ACT_24:22-27',)),
    ('Festus/Porcius Festus', 'Portius', ('ACT_25:1-12',)),
    ('Agrippa (Herod Agrippa II)', 'Agrippa', ('ACT_25:13-27','ACT_26:24-32')),
    )
assert len({personID or name for name,personID,_refs in IMPORTANT_PEOPLE_CHRONOLOGICAL_LIST}) == len(IMPORTANT_PEOPLE_CHRONOLOGICAL_LIST)
for personName, personRefName, personRefList in IMPORTANT_PEOPLE_CHRONOLOGICAL_LIST:
    assert isinstance( personName, str )
    assert isinstance( personRefName, str )
    assert personRefList, personName
    for personRef in personRefList:
        assert isinstance( personRef, str ) and 6<len(personRef)<15, f"{personName} {personRef=}"
        assert personRef.count('_')==1 and personRef.count(':')==1 and personRef.count('-')<=1 and ' ' not in personRef
        BBB,CV = personRef.split('-')[0].split( '_', 1 )
        assert BBB in BOOKLIST_66, f"{personName} {BBB=}"
        C,V = CV.split( ':', 1 )
        assert C.isdigit() and V.isdigit()


def _importantPeopleWithRVNames(chronologicalList, aliases):
    """Enrich the curated names from the names table, retaining chronology and identities."""
    entries = []
    for displayName,personID,passages in chronologicalList:
        namePart,separator,qualifier = displayName.partition(' (')
        names = namePart.split('/')
        rvNames = [variant for name in names for variant in oetRVNameVariants(name,aliases)]
        label = '/'.join(dict.fromkeys(names+rvNames))+separator+qualifier
        entries.append((label,personID,passages))
    return tuple(entries)


def _importantPeopleAlphabeticalList(chronologicalList):
    """Index every supplied name while retaining the person's identity, qualifier and passages."""
    entries = []
    for displayName,personID,passages in chronologicalList:
        namePart,separator,qualifier = displayName.partition(' (')
        suffix = separator+qualifier
        names = namePart.split('/')
        for name in names:
            otherNames = '/'.join(escape(other) for other in names if other != name)
            label = escape(name)+(f'/<small>{otherNames}</small>' if otherNames else '')+escape(suffix)
            entries.append((label,personID,passages))
    return tuple(sorted(entries,key=lambda row:re.sub(r'<[^>]+>','',row[0]).casefold()))


IMPORTANT_PEOPLE_ALPHABETICAL_LIST = _importantPeopleAlphabeticalList(IMPORTANT_PEOPLE_CHRONOLOGICAL_LIST)

CNTR_ROLE_NAME_DICT = {'N':'noun', 'S':'substantive adjective', 'A':'adjective', 'E':'determiner/case-marker', 'R':'pronoun',
                  'V':'verb', 'I':'interjection', 'P':'preposition', 'D':'adverb', 'C':'conjunction', 'T':'particle'}
CNTR_MOOD_NAME_DICT = {'I':'indicative', 'M':'imperative', 'S':'subjunctive',
            'O':'optative', 'N':'infinitive', 'P':'participle', 'e':'e'}
CNTR_TENSE_NAME_DICT = {'P':'present', 'I':'imperfect', 'F':'future', 'A':'aorist', 'E':'perfect', 'L':'pluperfect', 'U':'U', 'e':'per'}
CNTR_VOICE_NAME_DICT = {'A':'active', 'M':'middle', 'P':'passive', 'p':'pass', 'm':'mid', 'a':'act'}
CNTR_PERSON_NAME_DICT = {'1':'1st', '2':'2nd', '3':'3rd', 'g':'g'}
CNTR_CASE_NAME_DICT = {'N':'nominative', 'G':'genitive', 'D':'dative', 'A':'accusative', 'V':'vocative', 'g':'gen', 'n':'nom', 'a':'acc', 'd':'dat', 'v':'voc', 'U':'U'}
CNTR_GENDER_NAME_DICT = {'M':'masculine', 'F':'feminine', 'N':'neuter', 'm':'masc', 'f':'fem', 'n':'neu'}
CNTR_NUMBER_NAME_DICT = {'S':'singular', 'P':'plural', 's':'sg', 'p':'pl'}
CNTR_MORPHOLOGY_NAME_DICT = { 'AFP':'accusative,feminine,plural', 'AFS':'accusative,feminine,singular',
                                    'AMP':'accusative,masculine,plural', 'AMS':'accusative,masculine,singular',
                                    'ANP':'accusative,neuter,plural', 'ANS':'accusative,neuter,singular',
                                'DFP':'dative,feminine,plural', 'DFS':'dative,feminine,singular',
                                    'DMP':'dative,masculine,plural', 'DMS':'dative,masculine,singular',
                                    'DNP':'dative,neuter,plural', 'DNS':'dative,neuter,singular',
                                'GFP':'genitive,feminine,plural', 'GFS':'genitive,feminine,singular',
                                    'GMP':'genitive,masculine,plural', 'GMS':'genitive,masculine,singular',
                                    'GNP':'genitive,neuter,plural', 'GNS':'genitive,neuter,singular',
                                'NFP':'nominative,feminine,plural', 'NFS':'nominative,feminine,singular', 'NMP':'nominative,masculine,plural', 'NMS':'nominative,masculine,singular', 'NNP':'nominative,neuter,plural', 'NNS':'nominative,neuter,singular',
                                'VFP':'vocative,feminine,plural', 'VFS':'vocative,feminine,singular',
                                    'VMP':'vocative,masculine,plural', 'VMS':'vocative,masculine,singular',
                                    'VNP':'vocative,neuter,plural', 'VNS':'vocative,neuter,singular',
                            '...1A.P':'1st person,accusative,plural', '...1A.S':'1st person,accusative,singular',
                                    '...1AFP':'1st person,accusative,feminine,plural', '...1AFS':'1st person,accusative,feminine,singular',
                                    '...1AMP':'1st person,accusative,masculine,plural', '...1AMS':'1st person,accusative,masculine,singular',
                                    '...1ANP':'1st person,accusative,neuter,plural', '...1ANS':'1st person,accusative,neuter,singular',
                                '...1D.P':'1st person,dative,plural', '...1D.S':'1st person,dative,singular',
                                    '...1DFP':'1st person,dative,feminine,plural', '...1DFS':'1st person,dative,feminine,singular',
                                    '...1DMP':'1st person,dative,masculine,plural', '...1DMS':'1st person,dative,masculine,singular',
                                    '...1DNP':'1st person,dative,neuter,plural', '...1DNS':'1st person,dative,neuter,singular',
                                    '...1G.P':'1st person,genitive,plural', '...1G.S':'1st person,genitive,singular',
                                        '...1GFP':'1st person,genitive,feminine,plural', '...1GFS':'1st person,genitive,feminine,singular',
                                        '...1GMP':'1st person,genitive,masculine,plural', '...1GMS':'1st person,genitive,masculine,singular',
                                        '...1GNP':'1st person,genitive,neuter,plural',
                                '...1N.P':'1st person,nominative,plural', '...1N.S':'1st person,nominative,singular',
                                        '...1NFS':'1st person,nominative,feminine,singular',
                                        '...1NMP':'1st person,nominative,masculine,plural', '...1NMS':'1st person,nominative,masculine,singular',
                                        '...1NNP':'1st person,nominative,neuter,plural', '...1NNS':'1st person,nominative,neuter,singular',
                            '...2A.S':'2nd person,accusative,singular', '...2A.P':'2nd person,accusative,plural',
                                    '...2AFP':'2nd person,accusative,feminine,plural', '...2AFS':'2nd person,accusative,feminine,singular',
                                    '...2AMP':'2nd person,accusative,masculine,plural', '...2AMS':'2nd person,accusative,masculine,singular',
                                    '...2ANP':'2nd person,accusative,neuter,plural', '...2ANS':'2nd person,accusative,neuter,singular',
                                '...2D.P':'2nd person,dative,plural', '...2D.S':'2nd person,dative,singular',
                                    '...2DFP':'2nd person,dative,feminine,plural', '...2DFS':'2nd person,dative,feminine,singular',
                                    '...2DMP':'2nd person,dative,masculine,plural', '...2DMS':'2nd person,dative,masculine,singular',
                                    '...2DNS':'2nd person,dative,neuter,singular',
                                '...2G.P':'2nd person,genitive,plural', '...2G.S':'2nd person,genitive,singular',
                                    '...2GFS':'2nd person,genitive,feminine,singular',
                                    '...2GMP':'2nd person,genitive,masculine,plural', '...2GMS':'2nd person,genitive,masculine,singular',
                                '...2N.P':'2nd person,nominative,plural', '...2N.S':'2nd person,nominative,singular',
                                    '...2NFP':'2nd person,nominative,feminine,plural',
                                    '...2NMP':'2nd person,nominative,masculine,plural', '...2NMS':'2nd person,nominative,masculine,singular',
                                    '...2NNP':'2nd person,nominative,neuter,plural', '...2NNS':'2nd person,nominative,meuter,singular',
                                '...2VFP':'2nd person,vocative,feminine,plural', '...2VFS':'2nd person,vocative,feminine,singular',
                                '...2VMP':'2nd person,vocative,masculine,plural', '...2VMS':'2nd person,vocative,masculine,singular',
                                '...2VNP':'2nd person,vocative,neuter,plural', '...2VNS':'2nd person,vocative,neuter,singular',
                            '...3AFP':'3rd person,accusative,feminine,plural', '...3AFS':'3rd person,accusative,feminine,singular',
                                    '...3AMP':'3rd person,accusative,masculine,plural', '...3AMS':'3rd person,accusative,masculine,singular',
                                    '...3ANP':'3rd person,accusative,neuter,plural', '...3ANS':'3rd person,accusative,neuter,singular',
                                    '...3DFP':'3rd person,dative,feminine,plural', '...3DFS':'3rd person,dative,feminine,singular',
                                    '...3DMP':'3rd person,dative,masculine,plural', '...3DMS':'3rd person,dative,masculine,singular',
                                    '...3DNP':'3rd person,dative,neuter,plural', '...3DNS':'3rd person,dative,neuter,singular',
                                    '...3GFP':'3rd person,genitive,feminine,plural', '...3GFS':'3rd person,genitive,feminine,singular',
                                    '...3GMP':'3rd person,genitive,masculine,plural', '...3GMS':'3rd person,genitive,masculine,singular',
                                    '...3GNP':'3rd person,genitive,neuter,plural', '...3GNS':'3rd person,genitive,neuter,singular',
                                    '...3NFS':'3rd person,nominative,feminine,singular',
                                    '...3NMP':'3rd person,nominative,masculine,plural', '...3NMS':'3rd person,nominative,masculine,singular',
                                    '...3NNS':'3rd person,nominative,neuter,singular',
                                'IAA1..P':'indicative,aorist,active,1st person plural', 'IAA1..S':'indicative,aorist,active,1st person singular',
                                            'IAA2..P':'indicative,aorist,active,2nd person plural', 'IAA2..S':'indicative,aorist,active,2nd person singular',
                                            'IAA3..P':'indicative,aorist,active,3rd person plural', 'IAA3..S':'indicative,aorist,active,3rd person singular',
                                        'IAM1..P':'indicative,aorist,middle,1st person plural', 'IAM1..S':'indicative,aorist,middle,1st person singular',
                                            'IAM2..P':'indicative,aorist,middle,2nd person plural', 'IAM2..S':'indicative,aorist,middle,2nd person singular',
                                            'IAM3..P':'indicative,aorist,middle,3rd person plural', 'IAM3..S':'indicative,aorist,middle,3rd person singular',
                                        'IAP1..P':'indicative,aorist,passive,1st person plural', 'IAP1..S':'indicative,aorist,passive,1st person singular',
                                            'IAP2..P':'indicative,aorist,passive,2nd person plural', 'IAP2..S':'indicative,aorist,passive,2nd person singular',
                                            'IAP3..P':'indicative,aorist,passive,3rd person plural', 'IAP3..S':'indicative,aorist,passive,3rd person singular',
                                    'IEA1..P':'indicative,perfect,active,1st person plural', 'IEA1..S':'indicative,perfect,active,1st person singular',
                                        'IEA2..P':'indicative,perfect,active,2nd person plural', 'IEA2..S':'indicative,perfect,active,2nd person singular',
                                        'IEA3..P':'indicative,perfect,active,3rd person plural', 'IEA3..S':'indicative,perfect,active,3rd person singular',
                                    'IEM1..P':'indicative,perfect,middle,1st person plural', 'IEM1..S':'indicative,perfect,middle,1st person singular',
                                        'IEM2..P':'indicative,perfect,middle,2nd person plural', 'IEM2..S':'indicative,perfect,middle,2nd person singular',
                                        'IEM3..P':'indicative,perfect,middle,3rd person plural', 'IEM3..S':'indicative,perfect,middle,3rd person singular',
                                    'IEP1..P':'indicative,perfect,passive,1st person plural', 'IEP1..S':'indicative,perfect,passive,1st person singular',
                                        'IEP2..P':'indicative,perfect,passive,2nd person plural', 'IEP2..S':'indicative,perfect,passive,2nd person singular',
                                        'IEP3..P':'indicative,perfect,passive,3rd person plural', 'IEP3..S':'indicative,perfect,passive,3rd person singular',
                                    'IFA1..P':'indicative,future,active,1st person plural', 'IFA1..S':'indicative,future,active,1st person singular',
                                        'IFA2..P':'indicative,future,active,2nd person plural', 'IFA2..S':'indicative,future,active,2nd person singular',
                                        'IFA3..P':'indicative,future,active,3rd person plural', 'IFA3..S':'indicative,future,active,3rd person singular',
                                    'IFM1..P':'indicative,future,middle,1st person plural', 'IFM1..S':'indicative,future,middle,1st person singular',
                                        'IFM2..P':'indicative,future,middle,2nd person plural', 'IFM2..S':'indicative,future,middle,2nd person singular',
                                        'IFM3..P':'indicative,future,middle,3rd person plural', 'IFM3..S':'indicative,future,middle,3rd person singular',
                                    'IFP1..P':'indicative,future,passive,1st person plural', 'IFP1..S':'indicative,future,passive,1st person singular',
                                        'IFP2..P':'indicative,future,passive,2nd person plural', 'IFP2..S':'indicative,future,passive,2nd person singular',
                                        'IFP3..P':'indicative,future,passive,3rd person plural', 'IFP3..S':'indicative,future,passive,3rd person singular',
                                    'IIA1..P':'indicative,imperfect,active,1st person plural', 'IIA1..S':'indicative,imperfect,active,1st person singular',
                                        'IIA2..P':'indicative,imperfect,active,2nd person plural', 'IIA2..S':'indicative,imperfect,active,2nd person singular',
                                        'IIA3..P':'indicative,imperfect,active,3rd person plural', 'IIA3..S':'indicative,imperfect,active,3rd person singular',
                                        'IIM1..P':'indicative,imperfect,middle,1st person plural', 'IIM1..S':'indicative,imperfect,middle,1st person singular',
                                            'IIM2..P':'indicative,imperfect,middle,2nd person plural', 'IIM2..S':'indicative,imperfect,middle,2nd person singular',
                                            'IIM3..P':'indicative,imperfect,middle,3rd person plural', 'IIM3..S':'indicative,imperfect,middle,3rd person singular',
                                        'IIP1..P':'indicative,imperfect,passive,1st person plural', 'IIP1..S':'indicative,imperfect,passive,1st person singular',
                                            'IIP2..P':'indicative,imperfect,passive,2nd person plural',
                                            'IIP3..P':'indicative,imperfect,passive,3rd person plural', 'IIP3..S':'indicative,imperfect,passive,3rd person singular',
                                    'ILA1..P':'indicative,pluperfect,active,1st person plural', 'ILA1..S':'indicative,pluperfect,active,1st person singular',
                                        'ILA2..P':'indicative,pluperfect,active,2nd person plural', 'ILA2..S':'indicative,pluperfect,active,2nd person singular',
                                        'ILA3..P':'indicative,pluperfect,active,3rd person plural', 'ILA3..S':'indicative,pluperfect,active,3rd person singular',
                                    'ILM3..P':'indicative,pluperfect,middle,3rd person plural', 'ILM3..S':'indicative,pluperfect,middle,3rd person singular',
                                    'ILP3..S':'indicative,pluperfect,passive,3rd person singular',
                                    'IPA1..P':'indicative,present,active,1st person plural', 'IPA1..S':'indicative,present,active,1st person singular',
                                        'IPA2..P':'indicative,present,active,2nd person plural', 'IPA2..S':'indicative,present,active,2nd person singular',
                                        'IPA3..P':'indicative,present,active,3rd person plural', 'IPA3..S':'indicative,present,active,3rd person singular',
                                    'IPM1..P':'indicative,present,middle,1st person plural', 'IPM1..S':'indicative,present,middle,1st person singular',
                                        'IPM2..P':'indicative,present,middle,2nd person plural', 'IPM2..S':'indicative,present,middle,2nd person singular',
                                        'IPM3..P':'indicative,present,middle,3rd person plural', 'IPM3..S':'indicative,present,middle,3rd person singular',
                                    'IPP1..P':'indicative,present,passive,1st person plural', 'IPP1..S':'indicative,present,passive,1st person singular',
                                        'IPP2..P':'indicative,present,passive,2nd person plural', 'IPP2..S':'indicative,present,passive,2nd person singular',
                                        'IPP3..P':'indicative,present,passive,3rd person plural', 'IPP3..S':'indicative,present,passive,3rd person singular',
                                    'IUA3..P':'indicative,UNKNOWN,active,3rd person plural',
                                    'IUM3..P':'indicative,UNKNOWN,middle,3rd person plural',
                                'MAA2..P':'imperative,aorist,active,2nd person plural', 'MAA2..S':'imperative,aorist,active,2nd person singular',
                                    'MAA3..P':'imperative,aorist,active,3rd person plural', 'MAA3..S':'imperative,aorist,active,3rd person singular',
                                'MAM2..P':'imperative,aorist,middle,2nd person plural', 'MAM2..S':'imperative,aorist,middle,2nd person singular',
                                    'MAM3..P':'imperative,aorist,middle,3rd person plural', 'MAM3..S':'imperative,aorist,middle,3rd person singular',
                                'MAP2..P':'imperative,aorist,passive,2nd person plural', 'MAP2..S':'imperative,aorist,passive,2nd person singular',
                                    'MAP3..P':'imperative,aorist,passive,3rd person plural', 'MAP3..S':'imperative,aorist,passive,3rd person singular',
                                'MEA2..P':'imperative,perfect,active,2nd person plural',
                                    'MEA3..S':'imperative,perfect,active,3rd person singular',
                                'MEP2..P':'imperative,perfect,passive,2nd person plural', 'MEP2..S':'imperative,perfect,passive,2nd person singular',
                                'MPA2..P':'imperative,present,active,2nd person plural', 'MPA2..S':'imperative,present,active,2nd person singular',
                                    'MPA3..P':'imperative,present,active,3rd person plural', 'MPA3..S':'imperative,present,active,3rd person singular',
                                'MPM2..P':'imperative,present,middle,2nd person plural', 'MPM2..S':'imperative,present,middle,2nd person singular',
                                    'MPM3..P':'imperative,present,middle,3rd person plural', 'MPM3..S':'imperative,present,middle,3rd person singular',
                                'MPP2..P':'imperative,present,passive,2nd person plural', 'MPP2..S':'imperative,present,passive,2nd person singular',
                                    'MPP3..P':'imperative,present,passive,3rd person plural', 'MPP3..S':'imperative,present,passive,3rd person singular',
                                'NAA....':'infinitive,aorist,active', 'NAM....':'infinitive,aorist,middle', 'NAP....':'infinitive,aorist,passive',
                                    'NEA....':'infinitive,perfect,active', 'NEM....':'infinitive,perfect,middle', 'NEP....':'infinitive,perfect,passive',
                                    'NFA....':'infinitive,future,active', 'NFM....':'infinitive,future,middle', 'NFP....':'infinitive,future,passive',
                                    'NPA....':'infinitive,present,active', 'NPM....':'infinitive,present,middle', 'NPP....':'infinitive,present,passive',
                                'OAA3..P':'optative,aorist,active,3rd person plural', 'OAA3..S':'optative,aorist,active,3rd person singular',
                                'OAM1..S':'optative,aorist,middle,1st person singular',
                                    'OAM2..P':'optative,aorist,middle,2nd person plural',
                                    'OAM3..S':'optative,aorist,middle,3rd person singular',
                                'OAP3..S':'optative,aorist,passive,3rd person singular',
                                'OFA3..S':'optative,future,active,3rd person singular',
                                'OPA2..P':'optative,present,active,2nd person plural', 'OPA2..S':'optative,present,active,2nd person singular',
                                    'OPA3..P':'optative,present,active,3rd person plural', 'OPA3..S':'optative,present,active,3rd person singular',
                                'OPM1..S':'optative,present,middle,1st person singular',
                                    'OPM3..P':'optative,present,middle,3rd person plural', 'OPM3..S':'optative,present,middle,3rd person singular',
                                'PAA.AFP':'participle,aorist,active,accusative,feminine,plural', 'PAA.AFS':'participle,aorist,active,accusative,feminine,singular',
                                    'PAA.AMP':'participle,aorist,active,accusative,masculine,plural', 'PAA.AMS':'participle,aorist,active,accusative,masculine,singular',
                                    'PAA.ANP':'participle,aorist,active,accusative,neuter,plural', 'PAA.ANS':'participle,aorist,active,accusative,neuter,singular',
                                    'PAA.DFP':'participle,aorist,active,dative,feminine,plural', 'PAA.DFS':'participle,aorist,active,dative,feminine,singular',
                                    'PAA.DMP':'participle,aorist,active,dative,masculine,plural', 'PAA.DMS':'participle,aorist,active,dative,masculine,singular',
                                    'PAA.DNS':'participle,aorist,active,dative,neuter,singular',
                                    'PAA.GFS':'participle,aorist,active,genitive,feminine,singular',
                                    'PAA.GMP':'participle,aorist,active,genitive,masculine,plural', 'PAA.GMS':'participle,aorist,active,genitive,masculine,singular',
                                    'PAA.GNP':'participle,aorist,active,genitive,neuter,plural', 'PAA.GNS':'participle,aorist,active,genitive,neuter,singular',
                                    'PAA.NFP':'participle,aorist,active,nominative,feminine,plural', 'PAA.NFS':'participle,aorist,active,nominative,feminine,singular',
                                    'PAA.NMP':'participle,aorist,active,nominative,masculine,plural', 'PAA.NMS':'participle,aorist,active,nominative,masculine,singular',
                                    'PAA.NNP':'participle,aorist,active,nominative,neuter,plural', 'PAA.NNS':'participle,aorist,active,nominative,neuter,singular',
                                'PAM.AFS':'participle,aorist,middle,accusative,feminine,singular',
                                    'PAM.AMP':'participle,aorist,middle,accusative,masculine,plural', 'PAM.AMS':'participle,aorist,middle,accusative,masculine,singular',
                                    'PAM.ANP':'participle,aorist,middle,accusative,neuter,plural', 'PAM.ANS':'participle,aorist,middle,accusative,neuter,singular',
                                    'PAM.DMP':'participle,aorist,middle,dative,masculine,plural',
                                    'PAM.DNP':'participle,aorist,middle,dative,neuter,plural',
                                    'PAM.GFP':'participle,aorist,middle,genitive,feminine,plural', 'PAM.GFS':'participle,aorist,middle,genitive,feminine,singular',
                                    'PAM.GMP':'participle,aorist,middle,genitive,masculine,plural', 'PAM.GMS':'participle,aorist,middle,genitive,masculine,singular',
                                    'PAM.GNP':'participle,aorist,middle,genitive,neuter,plural', 'PAM.GNS':'participle,aorist,middle,genitive,neuter,singular',
                                    'PAM.NFP':'participle,aorist,middle,nominative,feminine,plural', 'PAM.NFS':'participle,aorist,middle,nominative,feminine,singular',
                                    'PAM.NMP':'participle,aorist,middle,nominative,masculine,plural', 'PAM.NMS':'participle,aorist,middle,nominative,masculine,singular',
                                    'PAM.NNS':'participle,aorist,middle,nominative,neuter,singular',
                                'PAP.AFS':'participle,aorist,passive,accusative,feminine,singular',
                                    'PAP.AMP':'participle,aorist,passive,accusative,masculine,plural', 'PAP.AMS':'participle,aorist,passive,accusative,masculine,singular',
                                    'PAP.ANP':'participle,aorist,passive,accusative,neuter,plural', 'PAP.ANS':'participle,aorist,passive,accusative,neuter,singular',
                                    'PAP.DFP':'participle,aorist,passive,dative,feminine,plural', 'PAP.DFS':'participle,aorist,passive,dative,feminine,singular',
                                    'PAP.DMS':'participle,aorist,passive,dative,masculine,singular',
                                    'PAP.DNP':'participle,aorist,passive,dative,neuter,plural', 'PAP.DNS':'participle,aorist,passive,dative,neuter,singular',
                                    'PAP.GFP':'participle,aorist,passive,genitive,feminine,plural', 'PAP.GFS':'participle,aorist,passive,genitive,feminine,singular',
                                    'PAP.GMP':'participle,aorist,passive,genitive,masculine,plural', 'PAP.GMS':'participle,aorist,passive,genitive,masculine,singular',
                                    'PAP.GNP':'participle,aorist,passive,genitive,neuter,plural', 'PAP.GNS':'participle,aorist,passive,genitive,neuter,singular',
                                    'PAP.NFP':'participle,aorist,passive,nominative,feminine,plural', 'PAP.NFS':'participle,aorist,passive,nominative,feminine,singular',
                                    'PAP.NMP':'participle,aorist,passive,nominative,masculine,plural', 'PAP.NMS':'participle,aorist,passive,nominative,masculine,singular',
                                    'PAP.NNP':'participle,aorist,passive,nominative,neuter,plural', 'PAP.NNS':'participle,aorist,passive,nominative,neuter,singular',
                                'PEA.AFS':'participle,perfect,active,accusative,feminine,singular',
                                    'PEA.AMP':'participle,perfect,active,accusative,masculine,plural', 'PEA.AMS':'participle,perfect,active,accusative,masculine,singular',
                                    'PEA.ANP':'participle,perfect,active,accusative,neuter,plural', 'PEA.ANS':'participle,perfect,active,accusative,neuter,singular',
                                    'PEA.DFP':'participle,perfect,active,dative,feminine,plural',
                                    'PEA.DMP':'participle,perfect,active,dative,masculine,plural', 'PEA.DMS':'participle,perfect,active,dative,masculine,singular',
                                    'PEA.DNS':'participle,perfect,active,dative,neuter,singular',
                                    'PEA.GFS':'participle,perfect,active,genitive,feminine,singular',
                                    'PEA.GMP':'participle,perfect,active,genitive,masculine,plural', 'PEA.GMS':'participle,perfect,active,genitive,masculine,singular',
                                    'PEA.GNP':'participle,perfect,active,genitive,neuter,plural',
                                    'PEA.NFP':'participle,perfect,active,nominative,feminine,plural', 'PEA.NFS':'participle,perfect,active,nominative,feminine,singular',
                                    'PEA.NMP':'participle,perfect,active,nominative,masculine,plural', 'PEA.NMS':'participle,perfect,active,nominative,masculine,singular',
                                    'PEA.NNP':'participle,perfect,active,nominative,neuter,plural', 'PEA.NNS':'participle,perfect,active,nominative,neuter,singular',
                                'PEM.AFS':'participle,perfect,middle,accusative,feminine,singular',
                                    'PEM.AMP':'participle,perfect,middle,accusative,masculine,plural', 'PEM.AMS':'participle,perfect,middle,accusative,masculine,singular',
                                    'PEM.ANS':'participle,perfect,middle,accusative,neuter,singular',
                                    'PEM.DFP':'participle,perfect,middle,dative,feminine,plural',
                                    'PEM.DMP':'participle,perfect,middle,dative,masculine,plural', 'PEM.DMS':'participle,perfect,middle,dative,masculine,singular',
                                    'PEM.DNS':'participle,perfect,middle,dative,neuter,singular',
                                    'PEM.GFS':'participle,perfect,middle,genitive,feminine,singular',
                                    'PEM.GMP':'participle,perfect,middle,genitive,masculine,plural',
                                    'PEM.GNP':'participle,perfect,middle,genitive,neuter,plural',
                                    'PEM.NFS':'participle,perfect,middle,nominative,feminine,singular',
                                    'PEM.NMP':'participle,perfect,middle,nominative,masculine,plural', 'PEM.NMS':'participle,perfect,middle,nominative,masculine,singular',
                                'PEP.AFP':'participle,perfect,passive,accusative,feminine,plural', 'PEP.AFS':'participle,perfect,passive,accusative,feminine,singular',
                                    'PEP.AMS':'participle,perfect,passive,accusative,masculine,singular', 'PEP.AMP':'participle,perfect,passive,accusative,masculine,plural',
                                    'PEP.ANP':'participle,perfect,passive,accusative,neuter,plural', 'PEP.ANS':'participle,perfect,passive,accusative,neuter,singular',
                                    'PEP.DFS':'participle,perfect,passive,dative,feminine,singular',
                                    'PEP.DNP':'participle,perfect,passive,dative,neuter,plural', 'PEP.DNS':'participle,perfect,passive,dative,neuter,singular',
                                    'PEP.DMP':'participle,perfect,passive,dative,masculine,plural', 'PEP.DMS':'participle,perfect,passive,dative,masculine,singular',
                                    'PEP.GFP':'participle,perfect,passive,genitive,feminine,plural', 'PEP.GFS':'participle,perfect,passive,genitive,feminine,singular',
                                    'PEP.GMP':'participle,perfect,passive,genitive,masculine,plural', 'PEP.GMS':'participle,perfect,passive,genitive,masculine,singular',
                                    'PEP.GNP':'participle,perfect,passive,genitive,neuter,plural', 'PEP.GNS':'participle,perfect,passive,genitive,neuter,singular',
                                    'PEP.NFP':'participle,perfect,passive,nominative,feminine,plural', 'PEP.NFS':'participle,perfect,passive,nominative,feminine,singular',
                                    'PEP.NMP':'participle,perfect,passive,nominative,masculine,plural', 'PEP.NMS':'participle,perfect,passive,nominative,masculine,singular',
                                    'PEP.NNP':'participle,perfect,passive,nominative,neuter,plural', 'PEP.NNS':'participle,perfect,passive,nominative,neuter,singular',
                                    'PEP.VFS':'participle,perfect,passive,vocative,feminine,singular',
                                    'PEP.VMP':'participle,perfect,passive,vocative,masculine,plural', 'PEP.VMS':'participle,perfect,passive,vocative,masculine,singular',
                                    'PEP.VNS':'participle,perfect,passive,vocative,neuter,singular',
                                'PFA.AMP':'participle,future,active,accusative,masculine,plural', 'PFA.AMS':'participle,future,active,accusative,masculine,singular',
                                    'PFA.ANP':'participle,future,active,accusative,neuter,plural',
                                    'PFA.GMP':'participle,future,active,genitive,masculine,plural',
                                    'PFA.NMP':'participle,future,active,nominative,masculine,plural', 'PFA.NMS':'participle,future,active,nominative,masculine,singular',
                                'PFM.AMP':'participle,future,middle,accusative,masculine,plural', 'PFM.AMS':'participle,future,middle,accusative,masculine,singular',
                                    'PFM.ANP':'participle,future,middle,accusative,neuter,plural', 'PFM.ANS':'participle,future,middle,accusative,neuter,singular',
                                    'PFM.NMP':'participle,future,middle,nominative,masculine,plural', 'PFM.NMS':'participle,future,middle,nominative,masculine,singular',
                                'PFP.GNP':'participle,future,passive,genitive,neuter,plural',
                                'PPA.AFP':'participle,present,active,accusative,feminine,plural', 'PPA.AFS':'participle,present,active,accusative,feminine,singular',
                                    'PPA.AMP':'participle,present,active,accusative,masculine,plural', 'PPA.AMS':'participle,present,active,accusative,masculine,singular',
                                    'PPA.ANP':'participle,present,active,accusative,neuter,plural', 'PPA.ANS':'participle,present,active,accusative,neuter,singular',
                                    'PPA.DFP':'participle,present,active,dative,feminine,plural', 'PPA.DFS':'participle,present,active,dative,feminine,singular',
                                    'PPA.DMP':'participle,present,active,dative,masculine,plural', 'PPA.DMS':'participle,present,active,dative,masculine,singular',
                                    'PPA.DNP':'participle,present,active,dative,neuter,plural', 'PPA.DNS':'participle,present,active,dative,neuter,singular',
                                    'PPA.GFP':'participle,present,active,genitive,feminine,plural', 'PPA.GFS':'participle,present,active,genitive,feminine,singular',
                                        'PPA.GMP':'participle,present,active,genitive,masculine,plural', 'PPA.GMS':'participle,present,active,genitive,masculine,singular',
                                        'PPA.GNP':'participle,present,active,genitive,neuter,plural', 'PPA.GNS':'participle,present,active,genitive,neuter,singular',
                                    'PPA.NFP':'participle,present,active,nominative,feminine,plural', 'PPA.NFS':'participle,present,active,nominative,feminine,singular',
                                    'PPA.NMP':'participle,present,active,nominative,masculine,plural', 'PPA.NMS':'participle,present,active,nominative,masculine,singular',
                                    'PPA.NNP':'participle,present,active,nominative,neuter,plural', 'PPA.NNS':'participle,present,active,nominative,neuter,singular',
                                    'PPA.VFS':'participle,present,active,vocative,feminine,singular',
                                    'PPA.VMP':'participle,present,active,vocative,masculine,plural', 'PPA.VMS':'participle,present,active,vocative,masculine,singular',
                                'PPM.AFP':'participle,present,middle,accusative,feminine,plural', 'PPM.AFS':'participle,present,middle,accusative,feminine,singular',
                                    'PPM.AMP':'participle,present,middle,accusative,masculine,plural', 'PPM.AMS':'participle,present,middle,accusative,masculine,singular',
                                    'PPM.ANP':'participle,present,middle,accusative,neuter,plural', 'PPM.ANS':'participle,present,middle,accusative,neuter,singular',
                                    'PPM.DFP':'participle,present,middle,dative,feminine,plural', 'PPM.DFS':'participle,present,middle,dative,feminine,singular',
                                    'PPM.DMP':'participle,present,middle,dative,masculine,plural', 'PPM.DMS':'participle,present,middle,dative,masculine,singular',
                                    'PPM.DNP':'participle,present,middle,dative,neuter,plural', 'PPM.DNS':'participle,present,middle,dative,neuter,singular',
                                    'PPM.GFP':'participle,present,middle,genitive,feminine,plural', 'PPM.GFS':'participle,present,middle,genitive,feminine,singular',
                                    'PPM.GMP':'participle,present,middle,genitive,masculine,plural', 'PPM.GMS':'participle,present,middle,genitive,masculine,singular',
                                    'PPM.GNP':'participle,present,middle,genitive,neuter,plural', 'PPM.GNS':'participle,present,middle,genitive,neuter,singular',
                                    'PPM.NFP':'participle,present,middle,nominative,feminine,plural', 'PPM.NFS':'participle,present,middle,nominative,feminine,singular',
                                    'PPM.NMP':'participle,present,middle,nominative,masculine,plural', 'PPM.NMS':'participle,present,middle,nominative,masculine,singular',
                                    'PPM.NNP':'participle,present,middle,nominative,neuter,plural', 'PPM.NNS':'participle,present,middle,nominative,neuter,singular',
                                    'PPM.VMP':'participle,present,middle,vocative,masculine,plural', 'PPM.VMS':'participle,present,middle,vocative,masculine,singular',
                                'PPP.AFP':'participle,present,passive,accusative,feminine,plural', 'PPP.AFS':'participle,present,passive,accusative,feminine,singular',
                                    'PPP.AMP':'participle,present,passive,accusative,masculine,plural', 'PPP.AMS':'participle,present,passive,accusative,masculine,singular',
                                    'PPP.ANP':'participle,present,passive,accusative,neuter,plural', 'PPP.ANS':'participle,present,passive,accusative,neuter,singular',
                                    'PPP.DFS':'participle,present,passive,dative,feminine,singular',
                                    'PPP.DMP':'participle,present,passive,dative,masculine,plural', 'PPP.DMS':'participle,present,passive,dative,masculine,singular',
                                    'PPP.DNP':'participle,present,passive,dative,neuter,plural', 'PPP.DNS':'participle,present,passive,dative,neuter,singular',
                                    'PPP.GFS':'participle,present,passive,genitive,feminine,singular',
                                    'PPP.GMP':'participle,present,passive,genitive,masculine,plural', 'PPP.GMS':'participle,present,passive,genitive,masculine,singular',
                                    'PPP.GNP':'participle,present,passive,genitive,neuter,plural', 'PPP.GNS':'participle,present,passive,genitive,neuter,singular',
                                    'PPP.NFP':'participle,present,passive,nominative,feminine,plural', 'PPP.NFS':'participle,present,passive,nominative,feminine,singular',
                                    'PPP.NMP':'participle,present,passive,nominative,masculine,plural', 'PPP.NMS':'participle,present,passive,nominative,masculine,singular',
                                    'PPP.NNP':'participle,present,passive,nominative,neuter,plural', 'PPP.NNS':'participle,present,passive,nominative,neuter,singular',
                                'SAA1..P':'subjunctive,aorist,active,1st person plural', 'SAA1..S':'subjunctive,aorist,active,1st person singular',
                                'SAA2..P':'subjunctive,aorist,active,2nd person plural', 'SAA2..S':'subjunctive,aorist,active,2nd person singular',
                                'SAA3..P':'subjunctive,aorist,active,3rd person plural', 'SAA3..S':'subjunctive,aorist,active,3rd person singular',
                                'SAM1..P':'subjunctive,aorist,middle,1st person plural', 'SAM1..S':'subjunctive,aorist,middle,1st person singular',
                                    'SAM2..P':'subjunctive,aorist,middle,2nd person plural', 'SAM2..S':'subjunctive,aorist,middle,2nd person singular',
                                    'SAM3..P':'subjunctive,aorist,middle,3rd person plural', 'SAM3..S':'subjunctive,aorist,middle,3rd person singular',
                                'SAP1..P':'subjunctive,aorist,passive,1st person plural', 'SAP1..S':'subjunctive,aorist,passive,1st person singular',
                                    'SAP2..P':'subjunctive,aorist,passive,2nd person plural', 'SAP2..S':'subjunctive,aorist,passive,2nd person singular',
                                    'SAP3..P':'subjunctive,aorist,passive,3rd person plural', 'SAP3..S':'subjunctive,aorist,passive,3rd person singular',
                                'SEA1..P':'subjunctive,perfect,active,1st person plural', 'SEA1..S':'subjunctive,perfect,active,1st person singular',
                                    'SEA2..S':'subjunctive,perfect,active,2nd person singular',
                                    'SEA3..P':'subjunctive,perfect,active,3rd person plural',
                                'SPA1..P':'subjunctive,present,active,1st person plural', 'SPA1..S':'subjunctive,present,active,1st person singular',
                                    'SPA2..P':'subjunctive,present,active,2nd person plural', 'SPA2..S':'subjunctive,present,active,2nd person singular',
                                    'SPA3..P':'subjunctive,present,active,3rd person plural', 'SPA3..S':'subjunctive,present,active,3rd person singular',
                                'SPM1..P':'subjunctive,present,middle,1st person plural', 'SPM1..S':'subjunctive,present,middle,1st person singular',
                                    'SPM2..P':'subjunctive,present,middle,2nd person plural', 'SPM2..S':'subjunctive,present,middle,2nd person singular',
                                    'SPM3..P':'subjunctive,present,middle,3rd person plural', 'SPM3..S':'subjunctive,present,middle,3rd person singular',
                                'SPP1..P':'subjunctive,present,passive,1st person plural', 'SPP1..S':'subjunctive,present,passive,1st person singular',
                                    'SPP2..P':'subjunctive,present,passive,2nd person plural',
                                    'SPP3..P':'subjunctive,present,passive,3rd person plural', 'SPP3..S':'subjunctive,present,passive,3rd person singular',
                                }
for morphologyCode,morphologyDescription in CNTR_MORPHOLOGY_NAME_DICT.items():
    if '1' in morphologyCode: assert '1st person,' in morphologyDescription or '1st person ' in morphologyDescription, f"{morphologyCode=}"
    if '2' in morphologyCode: assert '2nd person,' in morphologyDescription or '2nd person ' in morphologyDescription
    if '3' in morphologyCode: assert '3rd person,' in morphologyDescription or '3rd person ' in morphologyDescription
    if '.S' in morphologyCode: assert ',singular' in morphologyDescription or ' singular' in morphologyDescription
    if '.P' in morphologyCode: assert ',plural' in morphologyDescription or ' plural' in morphologyDescription
    if morphologyCode.startswith('I'): assert morphologyDescription.startswith('indicative,')
    if morphologyCode.startswith('M'): assert morphologyDescription.startswith('imperative,')
    if morphologyCode.startswith('N') and len(morphologyCode)>3: assert morphologyDescription.startswith('infinitive,')
    if morphologyCode.startswith('P'): assert morphologyDescription.startswith('participle,')
    if 'aorist' in morphologyDescription: assert 'A' in morphologyCode, f"{morphologyCode=}"
    if 'imperfect' in morphologyDescription: assert 'I' in morphologyCode, f"{morphologyCode=}"
    if 'imperative' in morphologyDescription: assert morphologyCode.startswith('M'), f"{morphologyCode=}"
    if 'infinitive' in morphologyDescription: assert morphologyCode.startswith('N'), f"{morphologyCode=}"
    if ',perfect' in morphologyDescription: assert 'E' in morphologyCode, f"{morphologyCode=}"
    if 'present' in morphologyDescription: assert 'P' in morphologyCode
    if 'nominative,' in morphologyDescription: assert 'N' in morphologyCode, f"{morphologyCode=}"
    if 'accusative,' in morphologyDescription: assert 'A' in morphologyCode, f"{morphologyCode=}"
    if 'dative,' in morphologyDescription: assert 'D' in morphologyCode, f"{morphologyCode=}"
    if 'genitive,' in morphologyDescription: assert 'G' in morphologyCode, f"{morphologyCode=}"
    if 'vocative,' in morphologyDescription: assert 'V' in morphologyCode, f"{morphologyCode=}"
    if ',feminine' in morphologyDescription: assert 'F' in morphologyCode, f"{morphologyCode=}"
    if ',masculine' in morphologyDescription: assert 'M' in morphologyCode, f"{morphologyCode=}"
    if ',neuter' in morphologyDescription: assert 'N' in morphologyCode, f"{morphologyCode=}"
    if morphologyCode.endswith('S'): assert morphologyDescription.endswith(',singular') or morphologyDescription.endswith(' singular')
    if morphologyCode.endswith('P'): assert morphologyDescription.endswith(',plural') or morphologyDescription.endswith(' plural')
    assert list(CNTR_MORPHOLOGY_NAME_DICT.values()).count(morphologyDescription) == 1, f"{morphologyDescription=}"
# See https://www.publiconsulting.com/wordpress/ancientgreek/chapter/16-prepositions/ for a concise list
KNOWN_GREEK_PREFIXES = ('a','amfi','ana','anti','apo','arχ',
            'dia','eis','ek','en','epi','ex',
            'huper','hupo','kata','meta',
            'para','peri','pro','pros',
            'sun') # In the LEMMA character set

# See https://hb.OpenScriptures.org/parsing/HebrewMorphologyCodes.html
OSHB_POS_DICT = { 'A':'adjective', 'C':'conjunction', 'D':'adverb', 'N':'noun', 'P':'pronoun',
                  'R':'preposition', 'S':'suffix', 'T':'particle', 'V':'verb',
                  'x':'(unknown)' }
OSHB_NOUN_DICT = { 'N':'noun',
                   'Nc':'common_noun', 'Ng':'noun_(gentilic)', 'Np':'proper_noun',
                   'Nx':'noun_(unknown_type)' }
OSHB_ADJECTIVE_DICT = { # 'A':'adjective',
                        'Aa':'adjective', 'Ac':'adjective_(cardinal_number)', 'Ag':'adjective_(gentilic)', 'Ao':'adjective_(ordinal_number)',
                        'Ax':'adjective_(unknown_type)' }
OSHB_HEBREW_VERB_STEM_DICT = { # 'V':'verb',
                  # Hebrew verb stems
                   'Vq':'qal_verb', 'VN':'niphal_verb', 'Vp':'piel_verb', 'VP':'pual_verb', 'Vh':'hiphil_verb', 'VH':'hophal_verb', 'Vt':'hithpael_verb',
                   'Vo':'polel_verb', 'VO':'polal_verb', 'Vr':'hithpolel_verb', 'Vm':'poel_verb', 'VM':'poel_verb', 'Vk':'pael_verb', 'VK':'pulal_verb',
                   'VQ':'qal_passive_verb', 'Vl':'pilpel_verb', 'VL':'polpal_verb', 'Vf':'hithpalpel_verb', 'VD':'nithpael_verb', 'Vj':'pealal_verb',
                   'Vi':'pilel_verb', 'Vu':'hothpaal_verb', 'Vc':'tiphil_verb', 'Vv':'hishtaphel_verb', 'Vw':'nithpael_verb', 'Vy':'nithpoel_verb', 'Vz':'hithpoel_verb',
                   'Vx':'verb_(unknown_stem)' }
OSHB_ARAMAIC_VERB_STEM_DICT = { # 'V':'verb',
                  # Aramaic verb stems
                   'Vq':'peal_verb', 'VQ':'peil_verb', 'Vu':'hithpeel_verb', 'Vp':'pael_verb', 'VP':'ithpaal_verb', 'VM':'hithpaal_verb',
                   'Va':'aphel_verb', 'Vh':'haphel_verb', 'Vs':'shaphel_verb', 'Ve':'shaphel_verb', 'VH':'hophal_verb', 'Vi':'ithpeel_verb', 'Vt':'hishtaphel_verb',
                   'Vv':'ishtaphel_verb', 'Vw':'hithaphel_verb', 'Vo':'polel_verb', 'Vz':'ithpoel_verb', 'Vr':'hithpolel_verb', 'Vf':'hithpalpel_verb',
                   'Vb':'hephal_verb', 'Vc':'tiphel', 'Vm':'poel_verb', 'Vl':'palpel_verb', 'VL':'ithpalpel_verb', 'VO':'ithpolel_verb', 'VG':'ittaphal_verb',
                   'Vx':'verb_(unknown_stem)' }
OSHB_VERB_CONJUGATION_TYPE_DICT = { # 'V':'verb',
                    'p':'perfect_(<i>qatal</i>)', 'q':'sequential_perfect_(<i>weqatal</i>)', 'i':'imperfect_(<i>yiqtol</i>)', 'w':'sequential_imperfect_(<i>wayyiqtol</i>)',
                    'h':'cohortative', 'j':'jussive', 'v':'imperative', 'r':'active_participle', 's':'passive_participle', 'a':'infinitive_absolute', 'c':'infinitive_construct' }
OSHB_PRONOUN_DICT = { 'Pd':'demonstrative_pronoun', 'Pf':'indefinite_pronoun', 'Pi':'interrogative_pronoun', 'Pp':'personal_pronoun', 'Pr':'relative_pronoun' }
OSHB_PARTICLE_DICT = { 'T':'particle',
                       'Ta':'affirmation_particle', 'Td':'definite_article', 'Te':'exhortation_particle', 'Ti':'interrogative_particle', 'Tj':'interjection_particle',
                       'Tm':'demonstrative_particle', 'Tn':'negative_particle', 'To':'direct_object_marker', 'Tr':'relative_particle' }
OSHB_PREPOSITION_DICT = { 'R':'preposition', 'Rd':'preposition_with_definite_article' }
OSHB_SUFFIX_DICT = { 'Sd':'directional_<i>he</i>_suffix', 'Sh':'paragogic_<i>he</i>_suffix', 'Sn':'paragogic_<i>nun</i>_suffix', 'Sp':'pronominal_suffix' }
OSHB_VERB_CONJUGATION_TYPE_DICT = { # 'V':'verb',
                    'p':'perfect_(<i>qatal</i>)', 'q':'sequential_perfect_(<i>weqatal</i>)', 'i':'imperfect_(<i>yiqtol</i>)', 'w':'sequential_imperfect_(<i>wayyiqtol</i>)',
                    'h':'cohortative', 'j':'jussive', 'v':'imperative', 'r':'active_participle', 's':'passive_participle', 'a':'infinitive_absolute', 'c':'infinitive_construct' }
OSHB_PERSON_DICT = { '1':'first', '2':'second', '3':'third',
                     'x':'(unknown)' }
OSHB_GENDER_DICT = { 'b':'both', # for nouns
                     'c':'common', # for verbs
                     'f':'feminine', 'm':'masculine',
                     'x':'(unknown)' }
OSHB_NUMBER_DICT = { 'd':'dual', 'p':'plural', 's':'singular',
                     'x':'(unknown)' }
OSHB_STATE_DICT = { 'a':'absolute', 'c':'construct', 'd':'determined' }

LC_FACSIMILE_PAGE_INDEX = { # from https://openlibrary.org/books/OL24998735M/The_Leningrad_Codex
    # Can be used in links https://archive.org/details/Leningrad_Codex/page/n{value-1}/mode/1up
    # Books of Moses:
    'GEN':7, 'EXO':67, 'LEV':117, 'NUM':151, 'DEU':201, 'MosesMasorah':244,
    # Prophets:
    'JOS':247, 'JDG':276, 'SA1':304, 'SA2':341, 'KI1':372, 'KI2':409,
    'ISA':445, 'JER':495, 'EZE':557,
    'HOS':612, 'JOL':619, 'AMO':622, 'OBA':628, 'JNA':629, 'MIC':631, 'NAH':635, 'HAB':637, 'ZEP':639, 'HAG':641, 'ZEC':643, 'MAL':653,
    'ProphetsMasorah':656,
    # Writings:
    'CH1':659, 'CH2':693,
    'PSA':736, 'JOB':798, 'PRO':823,
    'RUT':846, 'SNG':850, 'ECC':854, 'LAM':864, 'EST':869, 'DAN':879, 'EZR':899, 'NEH':912,
    'WritingsMasorah':930,
    'ArtisticDesigns':952,
    'SongOfTheVine':986 # (Moses ben Asher’s original composition)
    }

COMMON_ENGLISH_WORDS_LIST = ( # Ignore the most common words
    'God','Jesus','Lord', 'Joshua',
    'a','an','the','¬the','that','this','these','those',
    'and','for','but','if','as','therefore','in_order_that','because','so','then',
    'also','too','again','just',
    'here','there',
    'some','any',
    'one','ones', # Especially for LV
    'thing','things',
    # 'person','people',
    'to','from','unto', 'with', 'in','out', 'by','on','upon','into','of','at', 'up','down', 'before','after', 'under','over',
    'not','all',
    'what','who','whom','where','when','which','¬which',
    'you', 'he','we','they','I','she','you_all','it',
            'him','us','them','me','her',
    'your','his','our','their','my','its',
    'will','was','would','be','been','is','am','are','were','have','has','had','having','do','did','does','doing','can','may','let',
    'won\'t','didn\'t','don\'t',
    'I\'ll','we\'ll',
    'very',
    'say','saying','said','go','came','went', 'get','put',
    )
assert len(set(COMMON_ENGLISH_WORDS_LIST)) == len(COMMON_ENGLISH_WORDS_LIST) # No duplicates
SIMILAR_GLOSS_WORDS_TABLE = [
    # Each line (tuple) contains two tuples:
    #   The first is a list of words for existing glosses
    #   The second is a list of other glosses to also display as synonyms
    # NOTE: The glosses are the original VLT glosses -- not our adjusted OET-LV glosses
    # NOTE: Reversals are not automatic -- they have to be manually entered
    (('afraid','scared'),('frightened','terrified')),
    (('ancestor','ancestors'),('patriarch','patriarchs','elders')),
    (('anger',),('wrath','indignation')),
    (('angel','angels'),('messenger','messengers')),
    (('ark',),('box','boxes','chest','chests')),
    (('barley',),('grain','wheat')),
    (('blessed',),('blessing','blessings','bless','blesses','cursed')),
    (('boat','boats'),('ship','ships')),
    (('body','bodies'),('flesh',)),
    (('box','boxes'),('chest','chests','ark')),
    (('chair','chairs'),('seat','seats','throne','thrones')),
    (('chest','chests'),('box','boxes','ark')),
    (('chief_priest','chief_priests'),('priest','priests')),
    (('child','children'),('son','sons','daughter','daughters')),
    (('clean',),('moral','permissible','pure','unclean')),
    (('coin','coins'),('money','silver')),
    (('cry','cries','crying','cried'),('weep','weeps','weeping','weeped','mourn','mourns','mourning','mourned')),
    (('daughter','daughters'),('child','children')),
    (('devil',),('Satan',)),
    (('disbelief',),('unbelief','disbelieve')),
    (('door','doors'),('doorway','doorways','gate','gates')),
    (('doorway','doorways'),('door','doors','gate','gates')),
    (('dread',),('fear','terror')),
    (('earth',),('world','land')),
    (('enlighten','enlightened','enlightening'),('light','illuminate','illuminated','illuminating')),
    (('fallen',),('Nephelim',)),
    (('fear',),('dread','terror')),
    (('few',),('remnant','remainder')),
    (('flesh',),('body','bodies','carnal','meat')),
    (('fleshly',),('worldly',)),
    (('frighten','frightens','frightened','frightening'),('terrify','terrifies','terrified','terrifying','afraid')),
    (('fulfilment','fulfillment'),('fullness',)),
    (('fullness',),('fulfillment','fulfilment')),
    (('gate','gates'),('door','doors','doorway','doorways')),
    (('gift','gifts'),('reward','rewards')),
    (('glorious',),('honoured','honored','glory')),
    (('glory',),('honour','splendour','majesty','glorious')),
    (('grain',),('wheat','barley')),
    (('grave',),('Sheol',)),
    (('heart','hearts'),('mind','minds')),
    (('heaven','heavens'),('sky','skies','universe')),
    (('holiness',),('purity',)),
    (('house_servant','house_servants'),('servant','servants','attendant','attendants','slave','slaves')),
    (('illuminate','illuminated','illuminating'),('light','enlighten','enlightened','enlightening')),
    (('immediately',),('suddenly',)),
    (('indignation',),('anger','wrath')),
    (('Jesus',),('Joshua','Yeshua')),
    (('joined_together',),('united',)),
    (('Joshua',),('Jesus','Yeshua')),
    (('land',),('world','earth')),
    (('lamp','lamps'),('light','lights')),
    (('law','laws'),('statute','statutes','regulation','regulations')),
    (('logical',),('sensible','logic','logically')),
    (('light','lights'),('lamp','lamps')),
    (('lip','lips'),('mouth','mouths')),
    (('little',),('small',)),
    (('majesty',),('glory','splendour')),
    (('messenger','messengers'),('angel','angels')),
    (('mind','minds'),('heart','hearts')),
    (('money',),('silver','coin','coins')),
    (('mourn','mourns','mourning','mourned'),('weep','weeps','weeping','weeped','cry','cries','crying','cried')),
    (('mouth','mouths'),('lips','lip','tongue')),
    (('Nephelim',),('fallen',)),
    (('pagan','pagans'),('Gentile','Gentiles','Greeks')),
    (('path','paths'),('way','ways','road','roads')),
    (('patriach','patriarchs'),('ancestor','ancestors','elders')),
    (('priest','priests'),('chief_priest','chief_priests')),
    (('purity',),('holiness',)),
    (('regulation','regulations'),('law','laws','statute','statutes')),
    (('remnant',),('remainder','few')),
    (('reward','rewards'),('gift','gifts')),
    (('riches',),('wealth',)),
    (('road','roads'),('path','paths','way','ways')),
    (('Sabbath','Sabbaths'),('week','weeks','rest')),
    (('Satan',),('devil',)),
    (('scroll','scrolls'),('book','books','scipture','scriptures')),
    (('seat','seats'),('chair','chairs','throne','thrones')),
    (('seed',),('sperm',)),
    (('servant','servants'),('slave','slaves','house_servant','house_servants','attendant','attendants')),
    (('Sheol',),('grave',)),
    (('ship','ships'),('boat','boats')),
    (('silver',),('money','coin','coins')),
    (('sky','skies'),('heaven','heavens')),
    (('slave','slaves'),('servant','house_servant','servants','house_servants','attendant','attendants')),
    (('small',),('little',)),
    (('son','sons'),('child','children')),
    (('sperm',),('seed',)),
    (('splendour',),('glory','majesty')),
    (('statute','statutes'),('law','laws','regulation','regulations')),
    (('suddenly',),('immediately',)),
    (('terrify','terrifies','terrified','terrifying'),('frighten','frightens','frightened','frightening','afraid')),
    (('terror',),('dread','fear')),
    (('throne','thrones'),('chair','chairs','seat','seats')),
    (('unclean',),('immoral','prohibited','impure','clean')),
    (('united',),('joined_together',)),
    (('universe',),('world','heavens')),
    (('way','ways'),('path','paths','road','roads')),
    (('week','weeks'),('Sabbath','Sabbaths')),
    (('wealth',),('riches',)),
    (('weep','weeps','weeping','weeped'),('cry','cries','crying','cried','mourn','mourns','mourning','mourned')),
    (('wheat',),('grain','barley')),
    (('whence',),('therefore','accordingly','consequently')),
    (('world',),('earth','land','universe')),
    (('worldly',),('fleshly',)),
    (('wrath',),('anger','indignation')),
    ]
SIMILAR_GLOSS_WORDS_DICT = {} # We create this dict at load time as we check the above table
for firstWords,similarWords in SIMILAR_GLOSS_WORDS_TABLE:
    assert isinstance(firstWords,tuple) and isinstance(similarWords,tuple)
    for firstWord in firstWords:
        assert isinstance( firstWord, str )
        assert firstWord not in similarWords, f"{firstWord=}" # No duplicates
        assert firstWord not in SIMILAR_GLOSS_WORDS_DICT, f"{firstWord=}" # No duplicates
        fwList = list( firstWords )
        fwList.remove( firstWord )
        otherFirstWords = tuple( fwList )
        expandedSimilarWords = otherFirstWords + similarWords
        SIMILAR_GLOSS_WORDS_DICT[firstWord] = otherFirstWords + similarWords
    for similarWord in similarWords:
        assert isinstance( similarWord, str )
        assert similarWords.count(similarWord) == 1 # No duplicates
CONTRASTIVE_GLOSS_WORDS_TABLE = [
    # Each line (tuple) contains two tuples:
    #   The first is a list of words for existing glosses
    #   The second is a list of other glosses to also display as antonyms
    # NOTE: The glosses are the VLT glosses -- not our adjusted OET-LV glosses
    # NOTE: Reversals are not automatic -- they have to be manually entered
    (('sprinkle','sprinkled','sprinkling'),('baptize','baptized','baptizing')), (('baptize','baptized','baptizing'),('sprinkle','sprinkled','sprinkling')),
    (('dark','darkness'),('light',)), (('light',),('dark','darkness')),
    (('hot',),('cold',)), (('cold',),('hot',)),
    (('sexual_intercourse',),('homosexuals',)), (('homosexuals',),('sexual_intercourse',)), # both based on lemma koitē
    ]
CONTRASTIVE_GLOSS_WORDS_DICT = {} # We create this dict at load time as we check the above table
for firstWords,contrastiveWords in CONTRASTIVE_GLOSS_WORDS_TABLE:
    assert isinstance(firstWords,tuple) and isinstance(contrastiveWords,tuple)
    for firstWord in firstWords:
        assert isinstance( firstWord, str )
        assert firstWord not in contrastiveWords # No duplicates
        assert firstWord not in CONTRASTIVE_GLOSS_WORDS_DICT # No duplicates
        fwList = list( firstWords )
        fwList.remove( firstWord )
        otherFirstWords = tuple( fwList )
        expandedSimilarWords = otherFirstWords + contrastiveWords
        CONTRASTIVE_GLOSS_WORDS_DICT[firstWord] = otherFirstWords + contrastiveWords
    for contrastiveWord in contrastiveWords:
        assert isinstance( contrastiveWord, str )
        assert contrastiveWords.count(contrastiveWord) == 1 # No duplicates



def createOETReferencePages( level:int, outputFolderPath:Path, state:State ) -> bool:
    """
    Make pages for all the words and lemmas to link to.

    Sadly, there's almost identical code in make_table_pages() in OET convert_OET-LV_to_simple_HTML.py
    """
    if BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 5: fnPrint( DEBUGGING_THIS_MODULE, f"createOETReferencePages( {level}, {outputFolderPath}, {state.BibleVersions} )" )

    try: os.makedirs( outputFolderPath )
    except FileExistsError: pass # it was already there

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"\nCreating {'TEST ' if state.TEST_MODE_FLAG else ''}reference pages for OET…" )

    createOccurrencePages(level+1,outputFolderPath/'Occurrences',state)

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  Preprocessing OT word forms for OET…" )
    # Here we create our Dicts and Lists that we'll make the reference pages from
    # First make a list of each place the same Greek word (and matching morphology) is used
    state.OETRefData['OTFormUsageDict'], state.OETRefData['OTLemmaRowNumbersDict'] = defaultdict(list), defaultdict(list)
    state.OETRefData['OTWordRowNumbersDict'] = defaultdict(list)
    state.OETRefData['OTLemmaFormsDict'] = defaultdict(set)
    state.OETRefData['OTLemmaFormsCountDict'] = defaultdict(int)
    state.OETRefData['OTFormOETGlossesDict'] = defaultdict(set)
    state.OETRefData['OTFormOETGlossesCountDict'] = defaultdict(int)
    state.OETRefData['OTLemmaOETGlossesDict'] = defaultdict(set)
    state.OETRefData['OTLemmaGlossesDict'] = defaultdict(set)
    state.OETRefData['OTLemmaGlossesCountDict'] = defaultdict(int)
    state.OETRefData['OTLemmasForRootDict'] = defaultdict(set)
    state.OETRefData['OETOTGlossWordDict'] = defaultdict(list)
    state.OETRefData['OTLemmaGlossDict'] = {}
    state.OETRefData['OTStrongsRefs'] = defaultdict(set) # Key is like '358', entry is set of ref strings, e.g., {'GEN_1:1'}
    # startTime = time()
    preprocessHebrewWordsLemmasGlosses( [], state ) # Ignores these books (that must be processed manually)
    state.OETRefData['OETRVRenderings'] = loadRVRenderings( state.BibleLocations['OET-RV'] ) # LV word-table row numbers -> linked OET-RV words
    # if state.TEST_MODE_FLAG: vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"      preprocessHebrewWordsLemmasGlosses() took {(time()-startTime)/60:.2f} minutes.")
    # for ss,(sKey,refs) in enumerate( state.OETRefData['OTStrongsRefs'].items() ):
    #     print( f"{ss} {sKey=} {refs=}")
    startTime = time()
    create_Hebrew_word_pages( level+1, outputFolderPath.joinpath( 'HebWrd/' ), state )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"      create_Hebrew_word_pages() took {(time()-startTime)/60:.1f} minutes.")
    startTime = time()
    create_Hebrew_lemma_pages( level+1, outputFolderPath.joinpath( 'HebLem/' ), state )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"      create_Hebrew_lemma_pages() took {(time()-startTime)/60:.1f} minutes.")
    # Don't delete these as they're now required for creating the JSON word files for Bibleside reference pages
    # del state.OETRefData['OTFormUsageDict'], state.OETRefData['OTLemmaRowNumbersDict'], state.OETRefData['OTWordRowNumbersDict']
    # del state.OETRefData['OTFormOETGlossesDict'], state.OETRefData['OTLemmaOETGlossesDict'], state.OETRefData['OTLemmasForRootDict']
    # del state.OETRefData['OETOTGlossWordDict'], state.OETRefData['OTLemmaGlossDict']
    del state.OETRefData['OTFormOETGlossesCountDict']

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  Preprocessing NT word forms for OET…" )
    state.OETRefData['NTFormUsageDict'], state.OETRefData['NTLemmaDict'] = defaultdict(list), defaultdict(list)
    state.OETRefData['NTLemmaFormsDict'] = defaultdict(set)
    state.OETRefData['NTLemmaFormsCountDict'] = defaultdict(int)
    state.OETRefData['NTFormOETGlossesDict'], state.OETRefData['NTFormVLTGlossesDict'] = defaultdict(set), defaultdict(set)
    state.OETRefData['NTFormOETGlossesCountDict'] = defaultdict(int)
    state.OETRefData['NTLemmaOETGlossesDict'], state.OETRefData['NTLemmaVLTGlossesDict'] = defaultdict(set), defaultdict(set)
    state.OETRefData['NTLemmaOETGlossesCountDict'] = defaultdict(int)
    state.OETRefData['OETNTGlossWordDict'], state.OETRefData['VLTGlossWordDict'] = defaultdict(list), defaultdict(list)
    state.OETRefData['NTGreekLemmaDict'] = {}
    state.OETRefData['NTStrongsRefs'] = defaultdict(set) # Key is like '358', entry is set of ref strings, e.g., {'GEN_1:1'}
    # NOTE: The word table has Matthew at the beginning (whereas the OET places John and Mark at the beginning) so we do them first
    # startTime = time()
    preprocessGreekWordsLemmasGlosses( 'JHN', state ) # Only processes this book so it goes first
    preprocessGreekWordsLemmasGlosses( 'MRK', state )
    preprocessGreekWordsLemmasGlosses( ['JHN','MRK'], state ) # Ignores these books (that must be processed manually)
    # if state.TEST_MODE_FLAG: vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"      preprocessGreekWordsLemmasGlosses() took {(time()-startTime)/60:.2f} minutes.")
    startTime = time()
    create_Greek_word_pages( level+1, outputFolderPath.joinpath( 'GrkWrd/' ), state )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"      create_Greek_word_pages() took {(time()-startTime)/60:.1f} minutes.")
    del state.OETRefData['NTFormOETGlossesCountDict']
    startTime = time()
    create_Greek_lemma_pages( level+1, outputFolderPath.joinpath( 'GrkLem/' ), state )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"      create_Greek_lemma_pages() took {(time()-startTime)/60:.1f} minutes.")
    del state.OETRefData['NTLemmaFormsCountDict'], state.OETRefData['NTLemmaOETGlossesCountDict']

    bibleLexicon = BibleLexicon.getBibleLexicon()
    startTime = time()
    create_Hebrew_Strongs_pages( level+1, outputFolderPath.joinpath( 'HebStrng/' ), bibleLexicon, state )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"      create_Hebrew_Strongs_pages() took {(time()-startTime)/60:.1f} minutes.")
    # Don't delete these as they're now required for creating the JSON word files for Bibleside reference pages
    # del state.OETRefData['OTStrongsRefs']
    startTime = time()
    create_Greek_Strongs_pages( level+1, outputFolderPath.joinpath( 'GrkStrng/' ), bibleLexicon, state )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"      create_Greek_Strongs_pages() took {(time()-startTime)/60:.1f} minutes.")
    # del state.OETRefData['NTStrongsRefs']

    create_Hebrew_grammar_pages( level+1, outputFolderPath.joinpath( 'UHG/' ), state )
    create_Greek_grammar_pages( level+1, outputFolderPath.joinpath( 'UGG/' ), state )

    create_person_pages( level+1, outputFolderPath.joinpath( 'Per/' ), state )
    create_important_person_pages( level+1, outputFolderPath.joinpath( 'Per/' ), state )
    create_location_pages( level+1, outputFolderPath.joinpath( 'Loc/' ), state )

    create_statistics_pages( level+1, outputFolderPath.joinpath( 'Stats/' ), state )

    from oetDeuterocanon import createDCWordPages, DC_WORD_TABLE
    createDCWordPages(level+1, outputFolderPath / 'DCWrd', state)

    # Create index page for this folder
    filename = 'index.htm'
    filepath = outputFolderPath.joinpath( filename )
    top = makeTop(level, None, 'referenceIndex', None, state, metadata=(
        'Bible reference resources | Open Bible Data',
        'Browse biblical words, lemmas, Strong’s numbers, grammar, people, places and statistics.'))
    indexHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<h1 id="Top">Reference lists main contents page</h1>
<h2>{state.SITE_NAME}</h2>
<p class="note"><a href="HebWrd/index.htm#Top">Hebrew words index</a> <a href="HebWrd/transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><a href="HebLem/index.htm#Top">Hebrew lemmas index</a> <a href="HebLem/transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><a href="HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="GrkWrd/index.htm#Top">Greek words index</a> <a href="GrkWrd/transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><a href="GrkLem/index.htm#Top">Greek lemmas index</a> <a href="GrkLem/transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><a href="GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <a href="Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <a href="Per/index.htm#Top">All people index</a> <a href="Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="Stats/index.htm#Top">Bible statistics</a></p>
{'<p class="note"><a href="DCWrd/index.htm#Top">Additional-book Greek and Latin words index</a></p>'+NEWLINE if hasDCWordPages(state) else ''}{ubsHandbooksIndexHtml(level, state)}{makeBottom( level, None, 'referenceIndex' )}'''
    assert checkHtml( 'referenceIndex', indexHtml )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )

    # del state.OETRefData # No longer needed
    return True
# end of createOETReferencePages.createOETReferencePages


def grammarArticleHtml(level, filename, source, settings, language, code, state):
    """Insert the Docutils article and stylesheet into a single site document."""
    parts = docutils.core.publish_parts(source=source, writer_name='html', settings_overrides=settings)
    body = parts['html_body']
    collection = f'unfoldingWord {language} Grammar'
    isIndex = filename.stem == 'index'
    if isIndex:
        metadata = (f'{collection} — contents', f'Browse the {language} grammar by topic, from word forms to grammatical constructions.')
    else:
        heading = re.search(r'<h[1-6]\b[^>]*>(.*?)</h[1-6]>', body, re.DOTALL)
        subject = plainHtml(heading[1]) if heading else filename.stem.replace('_', ' ').capitalize()
        summary = re.search(r'<h[1-6]\b[^>]*>Summary</h[1-6]>\s*<p\b[^>]*>(.*?)</p>', body, re.DOTALL)
        description = plainHtml(summary[1]) if summary else ''
        metadata = (f'{subject} — {collection}', description or f'Read about {subject} in the {collection}.')
    top = makeTop(level, None, 'wordIndex', None, state, metadata=metadata)
    top = top.replace('</head>', parts['stylesheet'] + '\n</head>', 1)
    up = '../' if isIndex else 'index.htm#Top'
    nav = (f'<h1 id="Top">{collection} <a title="Go to {"contents" if isIndex else "index"} page" href="{up}">⌂</a> '
           f'<a title="Show details about this work" href="{"../"*level}{code}/details.htm#Top">©</a></h1>')
    if isIndex:
        nav += referenceIndexLinks(level, state)
    article = addGrammarPassages(body, level, f'{code}/{filename.name}', state)
    examples = grammarMorphologyExamples(f'{code}/{filename.name}', level, state)
    return f'{top}{nav}\n{article}{examples}{makeBottom(level, None, "word")}'


def create_Hebrew_grammar_pages( level:int, outputFolderPath:Path, state:State ) -> bool:
    """
    Take the unfoldingWord Grammar which is rST files (with many errors)
        and convert them to HTML using the docutils library
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  Making Hebrew grammar pages…" )

    try: os.makedirs( outputFolderPath )
    except FileExistsError: pass # it was already there

    # Provide context path to publish_string
    rst_folderpath = Path( '/srv/Bibles/unfoldingWordHelps/en_uhg/content/' )
    referenceRole = grammarReferenceRole(rst_folderpath)
    roles.register_local_role('ref', referenceRole)
    docutils_settings = {
        'report_level': 3 if state.TEST_MODE_FLAG else 5, # 1 shows every warning, 5 is completely quiet
        'halt_level': 5, # Prevents small warnings from breaking execution
        'strip_elements_with_classes': ['github-url'], # This automatically finds and deletes the :github_url: element from the output tree
        }

    # parts = docutils.core.publish_parts(source=rst_content, writer_name='html')
    # print( f"{parts.keys()=}")
    # parts.keys()= ['whole', 'encoding', 'errors', 'version', 'head_prefix', 'head', 'stylesheet', 'body_prefix', 'body_pre_docinfo',
    #   'docinfo', 'body', 'body_suffix', 'title', 'subtitle', 'header', 'footer', 'meta', 'fragment',
    #   'html_prolog', 'html_head', 'html_title', 'html_subtitle', 'html_body']

    # Process all the .rst files in that 'content' folder
    num_pages = 0
    for rst_filename in rst_folderpath.iterdir():
        if not rst_filename.is_file() or not rst_filename.name.endswith('.rst'): continue
        if state.TEST_MODE_FLAG: dPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    Processing UHG {rst_filename.name}…" )

        # Read the .rst file
        rst_filepath = rst_folderpath.joinpath( rst_filename )
        with open( rst_filepath, 'rt', encoding='utf-8' ) as rstFile:
            # Fix systematic errors in the unfoldingWord file names
            rst_content = rstFile.read().replace( '.txt', '.rst' ) \
                .replace( 'ci_flexible..rst', 'ci_flexible..txt' ) \
                .replace( 'consult_dictionary.rst', 'consult_dictionary.txt' ) \
                .replace( 'language.rst', 'language.txt' ) \
                .replace( 'particle_summary.rst', 'particle_summary.txt' ) \
                .replace( 'suffix_summary.rst', 'suffix_summary.txt' ) \
                .replace( 'noun_summary', 'noun-summary' ) \
                .replace( 'image:: images/', f'image:: {rst_folderpath}/images/' ) \
                .replace( 'include:: includes/', f'include:: {rst_folderpath}/includes/' ) # This last one makes the include path absolute
            if rst_filename.stem == 'index':
                rst_content = expandGrammarContents(rst_content, rst_folderpath)

        # Convert the rst to html using docutils package
        referenceRole.sourcePath = rst_filepath
        html_text = grammarArticleHtml(level, rst_filename, rst_content, docutils_settings, 'Hebrew', 'UHG', state)
        # Save the HTML file
        html_filepath = outputFolderPath.joinpath( rst_filename.name.replace( 'rst', 'htm' ).replace( 'fihtm', 'first' ) )
        with open( html_filepath, 'wt', encoding='utf-8' ) as uhgHtmlFile:
            uhgHtmlFile.write( html_text )
        num_pages += 1

    localiseGrammarLinks(outputFolderPath,outputFolderPath.parent)
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    Wrote {num_pages:,} Hebrew grammar pages." )
    return True
# end of createOETReferencePages.create_Hebrew_grammar_pages


def create_Greek_grammar_pages( level:int, outputFolderPath:Path, state:State ) -> bool:
    """
    Take the unfoldingWord Grammar which is rST files (with many errors)
        and convert them to HTML using the docutils library
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  Making Greek grammar pages…" )

    try: os.makedirs( outputFolderPath )
    except FileExistsError: pass # it was already there

    # Provide context path to publish_string
    rst_folderpath = Path( '/srv/Bibles/unfoldingWordHelps/en_ugg/content/' )
    referenceRole = grammarReferenceRole(rst_folderpath,
        {'../UHG/': Path('/srv/Bibles/unfoldingWordHelps/en_uhg/content/')})
    roles.register_local_role('ref', referenceRole)
    docutils_settings = {
        'report_level': 3 if state.TEST_MODE_FLAG else 5, # 1 shows every warning, 5 is completely quiet
        'halt_level': 5, # Prevents small warnings from breaking execution
        'strip_elements_with_classes': ['github-url'], # This automatically finds and deletes the :github_url: element from the output tree
        }

    # parts = docutils.core.publish_parts(source=rst_content, writer_name='html')
    # print( f"{parts.keys()=}")
    # parts.keys()= ['whole', 'encoding', 'errors', 'version', 'head_prefix', 'head', 'stylesheet', 'body_prefix', 'body_pre_docinfo',
    #   'docinfo', 'body', 'body_suffix', 'title', 'subtitle', 'header', 'footer', 'meta', 'fragment',
    #   'html_prolog', 'html_head', 'html_title', 'html_subtitle', 'html_body']

    # Process all the .rst files in that 'content' folder
    num_pages = 0
    for rst_filename in rst_folderpath.iterdir():
        if not rst_filename.is_file() or not rst_filename.name.endswith('.rst'): continue
        if state.TEST_MODE_FLAG: dPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    Processing UGG {rst_filename.name}…" )

        # Read the .rst file
        rst_filepath = rst_folderpath.joinpath( rst_filename )
        with open( rst_filepath, 'rt', encoding='utf-8' ) as rstFile:
            # Fix systematic errors in the unfoldingWord file names
            rst_content = rstFile.read().replace( '.txt', '.rst' ) \
                .replace( 'include:: en_uhg/content/', 'include:: /srv/Bibles/unfoldingWordHelps/en_uhg/content/' ) \
                .replace( 'image:: images/', f'image:: {rst_folderpath}/images/' ) \
                .replace( 'include:: includes/', f'include:: {rst_folderpath}/includes/' ) # This last one makes the include path absolute
            if rst_filename.stem == 'index':
                rst_content = expandGrammarContents(rst_content, rst_folderpath)

        # Convert the rst to html using docutils package
        referenceRole.sourcePath = rst_filepath
        html_text = grammarArticleHtml(level, rst_filename, rst_content, docutils_settings, 'Greek', 'UGG', state)
        # Save the HTML file
        html_filepath = outputFolderPath.joinpath( rst_filename.name.replace( 'rst', 'htm' ).replace( 'fihtm', 'first' ) )
        with open( html_filepath, 'wt', encoding='utf-8' ) as uggHtmlFile:
            uggHtmlFile.write( html_text )
        num_pages += 1

    localiseGrammarLinks(outputFolderPath,outputFolderPath.parent)
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    Wrote {num_pages:,} Greek grammar pages." )
    return True
# end of createOETReferencePages.create_Greek_grammar_pages


HebrewWordFileName = 'OET-LV_OT_word_table.tsv'
# HebrewMorphemeFileName = 'OET-LV_OT_morpheme_table.tsv'
HebrewLemmaFileName = 'OET-LV_OT_lemma_table.tsv'
def preprocessHebrewWordsLemmasGlosses( BBBSelection:str|list[str], state ) -> bool:
    """
    Makes all the lists and indexes of words, lemmas, and glosses
        to be used in words and lemma pages.

    If the first parameter is a string (BBB), only process that book.
    If the first parameter is a list (BBBs), ignore all those books.

    All results are written into lists and dicts in state.
    """
    if isinstance( BBBSelection, str ):
        processBBB = BBBSelection
        ignoreBBBs = BOOKLIST_OT39.remove( processBBB )
        assert bos_books_codes_py.is_old_testament_nr( processBBB )
    else:
        assert isinstance( BBBSelection, list )
        processBBB = None
        ignoreBBBs = BBBSelection

    with open( os.path.join(state.preloadedBibles['OET-LV'].OTsourceFolder, HebrewLemmaFileName), 'rt', encoding='UTF-8' ) as lemmaTSVfile:
        lemmaFileText = lemmaTSVfile.read()
    if lemmaFileText.startswith( BibleOrgSysGlobals.BOM ):
        logging.info( f"loadESFMWordFile: Detected UTF-16 Byte Order Marker in {HebrewLemmaFileName}" )
        lemmaFileText = lemmaFileText[1:] # Remove the Unicode Byte Order Marker (BOM)
    state.OETRefData['OTLemmaFullRowTable'] = lemmaFileText.rstrip( '\n' ).split( '\n' ) # Remove any blank line at the end then split
    # state.OETRefData['OTLemmaGlossDict'] = {lemmaLine.split('\t')[0]:lemmaLine.split('\t')[1] for lemmaLine in state.OETRefData['OTLemmaFullRowTable'][1:]}
    # assert len(state.OETRefData['OTLemmaGlossDict']) == len(state.OETRefData['OTLemmaFullRowTable']) - 1 # So no duplicate/overwritten entries
    state.OETRefData['OTLemmaGlossDict'] = {}
    for lemmaLine in state.OETRefData['OTLemmaFullRowTable'][1:]: # Don't use a dict comprehension because we need to detect duplicates
        lemmaHebrewKey,lemmaGlossesValue = lemmaLine.split('\t')
        vowellessLemma = removeHebrewVowelPointing( lemmaHebrewKey )
        # if lemmaHebrewKey=='בָּרָא': print( f"\n{lemmaHebrewKey=} {vowellessLemma=} {lemmaGlossesValue=} from {lemmaLine=}")
        for char in lemmaHebrewKey:
            assert 'ACCENT' not in unicodedata.name(char), f"{unicodedata.name(char)=} {lemmaHebrewKey=} {lemmaGlossesValue=}"
        assert lemmaHebrewKey not in state.OETRefData['OTLemmaGlossDict']
        state.OETRefData['OTLemmaGlossDict'][lemmaHebrewKey] = lemmaGlossesValue
        state.OETRefData['OTLemmasForRootDict'][vowellessLemma].add( lemmaHebrewKey )
    state.OETRefData['OTHebLemmaList'] = [lemmaLine.split('\t')[0] for lemmaLine in state.OETRefData['OTLemmaFullRowTable']]
    state.OETRefData['OTTransLemmaList'] = [transliterate_Hebrew(hebLemma) for hebLemma in state.OETRefData['OTHebLemmaList']]
    # print( f"\n{len(state.OETRefData['OTLemmaFullRowTable'])=} {len(state.OETRefData['OTLemmaGlossDict'])=}" )
    # print( f"\n{state.OETRefData['OTLemmaGlossDict']['בָּרָא']=}" )

    # with open( os.path.join(state.preloadedBibles['OET-LV'].OTsourceFolder, morphemeFileName), 'rt', encoding='UTF-8' ) as morphemeTSVfile:
    #     morphemeFileText = morphemeTSVfile.read()
    # if morphemeFileText.startswith( BibleOrgSysGlobals.BOM ):
    #     logging.info( f"loadESFMWordFile: Detected UTF-16 Byte Order Marker in {morphemeFileName}" )
    #     morphemeFileText = morphemeFileText[1:] # Remove the Unicode Byte Order Marker (BOM)
    # state.OETRefData['OTLemmaFullRowTable'] = morphemeFileText.rstrip( '\n' ).split( '\n' ) # Remove any blank line at the end then split
    # # Uses less memory to keep the rows as single strings, rather than separating the columns at the tabs now

    started = False
    for n, columns_string in enumerate( state.OETRefData['word_tables'][HebrewWordFileName][1:], start=1 ):
        if (processBBB is not None and columns_string.startswith(processBBB)) \
        or (processBBB is None and columns_string[:3] not in ignoreBBBs):
            started = True
            ref, rowType, _morphemeRowList, lemmaRowList, strongsField, morphology, _word, noCantillations, morphemeGlosses, contextualMorphemeGlosses, wordGloss, contextualWordGloss, glossCapitalisation, glossPunctuation, glossOrder, glossInsert, role, nesting, tags = columns_string.split( '\t' )
            vRef = ref.split( 'w' )[0]
            # if _ref == 'JOS_17:15w12' or '1214' in lemmaRowList:
            #     print( f"{_ref} ({len(state.OETRefData['OTWordRowNumbersDict'][1214])}) {state.OETRefData['OTWordRowNumbersDict'][1214]=}" )
            # elif _ref == 'MAL_3:24':
            #     print( f"({len(state.OETRefData['OTWordRowNumbersDict'][1214])}) {state.OETRefData['OTWordRowNumbersDict'][1214]=}" )
            gloss = contextualWordGloss if contextualWordGloss else wordGloss if wordGloss else contextualMorphemeGlosses if contextualMorphemeGlosses else morphemeGlosses
            formMorph2Tuple = (noCantillations, morphology)
            # if '1254' in strongs:
            #     print( f"{_ref=} {rowType=} {_morphemeRowList=} {lemmaRowList=} {strongs=} {morphology=} {_word=} {noCantillations=} {morphemeGlosses=} {contextualMorphemeGlosses=} {wordGloss=} {contextualWordGloss=} {glossCapitalisation=} {glossPunctuation=} {glossOrder=} {glossInsert=} {role=} {nesting=} {tags=}\n   {gloss=} {formMorph2Tuple=}" )
            state.OETRefData['OTFormUsageDict'][formMorph2Tuple].append( n )
            state.OETRefData['OTLemmaRowNumbersDict'][noCantillations] = []
            for strongsNumber in strongsField.replace( ' ', ',' ).replace( '+', '' ).split( ',' ): # e.g., 'l,m,8179+' or 'b,5788 a'
                if strongsNumber.isdigit():
                    state.OETRefData['OTStrongsRefs'][strongsNumber].add( vRef )
            # print( f"{lemmaRowList=}" )
            if lemmaRowList: # (Doesn't exist for 'seg' rows)
                for lemmaRowNumberStr in lemmaRowList.split( ',' ):
                    try:
                        lemmaRowNumber = int( lemmaRowNumberStr )
                        if lemmaRowNumber < len( state.OETRefData['OTHebLemmaList'] ): # Guard against any out-of-range lemma row numbers
                            lemmaKey = state.OETRefData['OTHebLemmaList'][lemmaRowNumber]
                            state.OETRefData['OTLemmaFormsDict'][lemmaKey].add( formMorph2Tuple )
                            state.OETRefData['OTLemmaFormsCountDict'][(lemmaKey, *formMorph2Tuple)] += 1
                            if gloss:
                                state.OETRefData['OTLemmaGlossesDict'][lemmaKey].add( gloss )
                                state.OETRefData['OTLemmaGlossesCountDict'][(lemmaKey, gloss)] += 1
                        state.OETRefData['OTLemmaRowNumbersDict'][noCantillations].append( lemmaRowNumber )
                        state.OETRefData['OTWordRowNumbersDict'][lemmaRowNumber].append( n )
                    except ValueError: # '###MISSING-B3###'
                        # print( f"preprocessHebrewWordsLemmasGlosses ignored {lemmaRowNumberStr=} from {n} {columns_string=}" ); assert False, "We want to stop here"
                        pass
            # print( f"{_word=} {noCantillations=} {_morphemeRowList=} {lemmaRowList=} {state.OETRefData['OTLemmaRowNumbersDict'][noCantillations]=}" )
            # for lrn in state.OETRefData['OTLemmaRowNumbersDict'][noCantillations]: print( f"  {lrn=}: {state.OETRefData['OTWordRowNumbersDict'][lrn]=}")
            if gloss:
                state.OETRefData['OTFormOETGlossesDict'][formMorph2Tuple].add( gloss )
                state.OETRefData['OTFormOETGlossesCountDict'][(noCantillations, morphology, gloss)] += 1
                state.OETRefData['OTLemmaOETGlossesDict'][noCantillations].add( gloss )
                if gloss != 'DOM':
                    adjGloss = ( gloss.replace( '\\untr DOM\\untr*', '' ).replace( 'DOM', '' )
                                    .replace( '\\nd ', '' ).replace( '\\nd*', '' )
                                    .replace( '_~_', ' ' )
                                    .replace( '(cmp)', '' )
                                    .replace( '[s]', '' ).replace( '[es]', '' )
                                    .replace( '(ms)', '' ).replace( '(m)', '' ).replace( '(fs)', '' )
                                    .replace( '//', ' ' ).replace( '/', ' ' ).replace( '_', ' ' ).replace( '=', ' ' ).replace( ',', ' ' )
                                    #.replace( '[', ' ' ).replace( ']', ' ' ) # We'll delete these below
                                    .replace( '(', ' ' ).replace( ')', ' ' )
                                    .replace( '   ', ' ' ).replace( '  ', ' ' ).strip() )
                    # if '[' in gloss: print( f"{_ref} {gloss=} {adjGloss=}")
                    if adjGloss:
                        for someGlossWord in adjGloss.split( ' ' ):
                            assert someGlossWord, f"{someGlossWord=} {gloss=} {adjGloss=}"
                            if someGlossWord.startswith('[') and someGlossWord.endswith(']'):
                                if someGlossWord[1:-1] not in COMMON_ENGLISH_WORDS_LIST \
                                and someGlossWord[1:-1] not in ('fem','masc',
                                                                'person','people',
                                                                'man','men','woman','women','son','daughter',
                                                                'cubits','times','portion',
                                                                'belongs','belonged'):
                                    if BibleOrgSysGlobals.verbosityLevel >= 3: dPrint( 'Info', DEBUGGING_THIS_MODULE, f"      preprocessHebrewWordsLemmasGlosses is ignoring {someGlossWord=} (assumed to be an added word) from {gloss=}")
                                continue
                            if someGlossWord not in COMMON_ENGLISH_WORDS_LIST \
                            or someGlossWord == adjGloss: # it's the entire gloss
                                # print( f"{n} {_ref} {someGlossWord=} from {gloss=}")
                                # assert n not in state.OETRefData['OETOTGlossWordDict'][someGlossWord] # There are some rare instances like the=time//this_time
                                state.OETRefData['OETOTGlossWordDict'][someGlossWord].append( n )
            # if noCantillations in state.OETRefData['OTHebrewLemmaDict']:
            #     # assert state.OETRefData['NTGreekLemmaDict'][noCantillations] == GrkLemma, f"{n=} {_ref} {noCantillations=} {GrkLemma=} {state.OETRefData['NTGreekLemmaDict'][SRLemma]=}"
            #     if state.OETRefData['OTHebrewLemmaDict'][noCantillations] != GrkLemma:
            #         dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"    {n=} {_ref} {noCantillations=} {GrkLemma=} {state.OETRefData['OTHebrewLemmaDict'][noCantillations]=}" )
            # state.OETRefData['OTHebrewLemmaDict'][noCantillations] = noCantillations
        elif processBBB and started:
            break # Must have already finished the desired book(s)

    return True
# end of createOETReferencePages.preprocessHebrewWordsLemmasGlosses


GreekWordFileName = 'OET-LV_NT_word_table.tsv'
def preprocessGreekWordsLemmasGlosses( BBBSelection:str|list[str], state ) -> bool:
    """
    Makes all the lists and indexes of words, lemmas, and glosses
        to be used in words and lemmas pages.

    If the first parameter is a string (BBB), only process that book.
    If the first parameter is a list (BBBs), ignore all those books.

    Concerning glosses, it handles both the OET adjusted glosses
        and also the original VLT glosses for comparison.

    All results are written into lists and dicts in state.
    """
    if isinstance( BBBSelection, str ):
        processBBB = BBBSelection
        ignoreBBBs = BOOKLIST_NT27.remove( processBBB )
        assert bos_books_codes_py.is_new_testament_nr( processBBB )
    else:
        assert isinstance( BBBSelection, list )
        processBBB = None
        ignoreBBBs = BBBSelection

    started = False
    for n, columns_string in enumerate( state.OETRefData['word_tables'][GreekWordFileName][1:], start=1 ):
        if (processBBB is not None and columns_string.startswith(processBBB)) \
        or (processBBB is None and columns_string[:3] not in ignoreBBBs):
            started = True
            ref, greekWord, SRLemma, GrkLemma, VLTGlossWordsStr, OETGlossWordsStr, _glossCaps, probability, extendedStrongs, roleLetter, morphology, _tagsStr = columns_string.split( '\t' )
            vRef = ref.split( 'w', 1 )[0]
            if probability:
                OETFormattedGlossWords = formatNTSpansGlossWords( OETGlossWordsStr )
                VLTFormattedGlossWords = formatNTSpansGlossWords( VLTGlossWordsStr )
                formMorph3Tuple = (greekWord, roleLetter, None if morphology=='None' else morphology)
                state.OETRefData['NTFormUsageDict'][formMorph3Tuple].append( n )
                state.OETRefData['NTLemmaDict'][SRLemma].append( n )
                state.OETRefData['NTLemmaFormsDict'][SRLemma].add( formMorph3Tuple )
                state.OETRefData['NTLemmaFormsCountDict'][(SRLemma,greekWord,roleLetter,None if morphology=='None' else morphology)] += 1
                state.OETRefData['NTFormOETGlossesDict'][formMorph3Tuple].add( OETFormattedGlossWords )
                state.OETRefData['NTFormOETGlossesCountDict'][(greekWord, roleLetter, None if morphology=='None' else morphology, OETFormattedGlossWords)] += 1
                state.OETRefData['NTFormVLTGlossesDict'][formMorph3Tuple].add( VLTFormattedGlossWords )
                state.OETRefData['NTLemmaOETGlossesDict'][SRLemma].add( OETFormattedGlossWords )
                state.OETRefData['NTLemmaOETGlossesCountDict'][(SRLemma, OETFormattedGlossWords)] += 1
                state.OETRefData['NTLemmaVLTGlossesDict'][SRLemma].add( VLTFormattedGlossWords )
                for someGlossWord in OETGlossWordsStr.split( ' ' ):
                    if '˓' not in someGlossWord and '˱' not in someGlossWord and '‹' not in someGlossWord: # We only want the main words
                        assert n not in state.OETRefData['OETNTGlossWordDict'][someGlossWord]
                        state.OETRefData['OETNTGlossWordDict'][someGlossWord].append( n )
                for someGlossWord in VLTGlossWordsStr.split( ' ' ):
                    if '˓' not in someGlossWord and '˱' not in someGlossWord and '‹' not in someGlossWord: # We only want the main words
                        assert n not in state.OETRefData['VLTGlossWordDict'][someGlossWord]
                        state.OETRefData['VLTGlossWordDict'][someGlossWord].append( n )
                if SRLemma in state.OETRefData['NTGreekLemmaDict']:
                    # assert state.OETRefData['NTGreekLemmaDict'][SRLemma] == GrkLemma, f"{n=} {_ref} {SRLemma=} {GrkLemma=} {state.OETRefData['NTGreekLemmaDict'][SRLemma]=}"
                    if state.OETRefData['NTGreekLemmaDict'][SRLemma] != GrkLemma:
                        if BibleOrgSysGlobals.verbosityLevel >= 4: dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"    {n=} {ref} {SRLemma=} {GrkLemma=} {state.OETRefData['NTGreekLemmaDict'][SRLemma]=}" )
                state.OETRefData['NTGreekLemmaDict'][SRLemma] = GrkLemma
            state.OETRefData['NTStrongsRefs'][extendedStrongs[:-1]].add( vRef ) # We drop the final digit
        elif processBBB and started:
            break # Must have already finished the desired book(s)

    return True
# end of createOETReferencePages.preprocessGreekWordsLemmasGlosses


forward_slash_regex = re.compile( '[a-zⱪō]/[a-zA-Z[(]')
def formatNTSpansGlossWords( glossWords:str ) -> str:
    """
    Put HTML spans about the various parts of the gloss Words string
        to replace our pre, helper, and post special character markers.
    """
    # Because we have entries like 'Mōsaʸs/(Mosheh)', 'apprentices/followers', and 'chosen_one/messiah',
    #   we can get messed up with glossHelper spans
    adjustedGlossWords = glossWords
    # if glossWords.count('/') in (1,3,5):
    #     while (match := forward_slash_regex.search( adjustedGlossWords )):
    #         # print( f"Found match {match} in {adjustedGlossWords=}")
    #         adjustedGlossWords = f'{adjustedGlossWords[:match.start()+1]}__SLASH__{adjustedGlossWords[match.end()-1:]}'
    #         # print( f"{adjustedGlossWords=}" ); assert False, "We want to stop here"
    # assert adjustedGlossWords.count('/') in (0,2,4), f"{adjustedGlossWords=} from {glossWords=}"

    result = openbibledata_rust.formatNTSpansGlossWords( adjustedGlossWords )
    assert result.count('<span ') == result.count('</span>'), f"{result=} from {glossWords=}"
    assert result.count('<sup>') == result.count('</sup>'), f"{result=} from {glossWords=}"
    assert '\\' not in result, result
    return result.replace( '__SLASH__', '/' )
# end of createOETReferencePages.formatNTSpansGlossWords


NUM_BEFORE_AND_AFTER = 3
def formatNTContextSpansOETGlossWords( rowNum:int, state:State ) -> str:
    """
    Get this and previous gloss words in context.

    TODO: Need to take GlossOrder into account
    """
    # NT = bos_books_codes_py.is_new_testament_nr( BBB )

    fOriginalWordRef, _fGreekWord, _fSRLemma, _fGrkLemma, _fVLTGlossWords, fOETGlossWords, _fGlossCaps, fProbability, _fExtendedStrongs, _fRoleLetter, _fMorphology, _fTagsStr = state.OETRefData['word_tables'][GreekWordFileName][rowNum].split( '\t' )
    # print( f"formatNTContextSpansOETGlossWords( {rowNum:,} ) at {fOriginalWordRef}" )
    fOriginalBCV = fOriginalWordRef.split( 'w', 1 )[0]

    glossWordsList = [f'<b>{formatNTSpansGlossWords(fOETGlossWords)}</b>']

    rowCount, fN = 0, rowNum
    while rowCount < NUM_BEFORE_AND_AFTER:
        fN -= 1
        if fN < 1: break
        fWordRef, _fGreekWord, _fSRLemma, _fGrkLemma, _fVLTGlossWords, fOETGlossWords, _fGlossCaps, fProbability, _fExtendedStrongs, _fRoleLetter, _fMorphology, _fTagsStr = state.OETRefData['word_tables'][GreekWordFileName][fN].split( '\t' )
        if not fWordRef.startswith( fOriginalBCV ): break # Stay in this verse
        # print( f"{fWordRef} {fProbability=} {fGlossWords=}" )
        if fProbability == 'None': fProbability = None
        if fProbability and fOETGlossWords[0]!='¬':
            glossWordsList.insert( 0, formatNTSpansGlossWords(fOETGlossWords) )
            rowCount += 1

    rowCount, fN = 0, rowNum
    while rowCount < NUM_BEFORE_AND_AFTER:
        fN += 1
        if fN >= len(state.OETRefData['word_tables'][GreekWordFileName]): break
        fWordRef, _fGreekWord, _fSRLemma, _fGrkLemma, _fVLTGlossWords, fOETGlossWords, _fGlossCaps, fProbability, _fExtendedStrongs, _fRoleLetter, _fMorphology, _fTagsStr = state.OETRefData['word_tables'][GreekWordFileName][fN].split( '\t' )
        if not fWordRef.startswith( fOriginalBCV ): break # Stay in this verse
        # print( f"{fWordRef} {fProbability=} {fGlossWords=}" )
        if fProbability == 'None': fProbability = None
        if fProbability and fOETGlossWords[0]!='¬':
            glossWordsList.append( formatNTSpansGlossWords(fOETGlossWords) )
            rowCount += 1

    result = ' '.join( glossWordsList ).replace('\\sup ','<sup>').replace('\\sup*','</sup>')
    assert result.count('<span ') == result.count('</span>'), f"{result=} from {glossWordsList=}"
    assert result.count('<sup>') == result.count('</sup>'), f"{result=} from {glossWordsList=}"
    assert '\\' not in result
    return result
# end of createOETReferencePages.formatNTContextSpansOETGlossWords


def convert_Hebrew_word_gloss_spans( engGloss:str ) -> str:
    """
    """
    assert '<span class="ul">' not in engGloss # already
    result = openbibledata_rust.convertHebrewWordGlossSpans( engGloss )
    assert '\\' not in result, f"convert_Hebrew_word_gloss_spans( {engGloss=} ) -> {result=}"
    return result
# end of createOETReferencePages.convert_Hebrew_word_gloss_spans

HEBREW_POS_TYPE_TABLE = { # Maps broad PoS names to UHG links (used in the else branch for conjunction/adverb)
    'adverb': '<a title="Go to grammar page" href="../UHG/adverb.htm#Top">adverb</a>',
    'conjunction': '<a title="Go to grammar page" href="../UHG/conjunction.htm#Top">conjunction</a>',
    'noun': '<a title="Go to grammar page" href="../UHG/noun.htm#Top">noun</a>',
    'adjective': '<a title="Go to grammar page" href="../UHG/adjective.htm#Top">adjective</a>',
    'pronoun': '<a title="Go to grammar page" href="../UHG/pronoun.htm#Top">pronoun</a>',
    'particle': '<a title="Go to grammar page" href="../UHG/particle.htm#Top">particle</a>',
    'preposition': '<a title="Go to grammar page" href="../UHG/preposition.htm#Top">preposition</a>',
    'suffix': '<a title="Go to grammar page" href="../UHG/suffix.htm#Top">suffix</a>',
    'verb': '<a title="Go to grammar page" href="../UHG/verb.htm#Top">verb</a>',
}
HEBREW_NOUN_TYPE_TABLE = {
    'noun': '<a title="Go to grammar page" href="../UHG/noun.htm#Top">noun</a>',
    'common_noun': '<a title="Go to grammar page" href="../UHG/noun_common.htm#Top">common_noun</a>',
    'noun_(gentilic)': '<a title="Go to grammar page" href="../UHG/noun_gentilic.htm#Top">noun_(gentilic)</a>',
    'proper_noun': '<a title="Go to grammar page" href="../UHG/noun_proper_name.htm#Top">proper_noun</a>',
}
HEBREW_VERB_TYPE_TABLE = { # Maps verb stem names (from OSHB_HEBREW_VERB_STEM_DICT) to UHG links
    'hiphil_verb': '<a title="Go to grammar page" href="../UHG/stem_hiphil.htm#Top">hiphil_verb</a>',
    'hishtaphel_verb': '<a title="Go to grammar page" href="../UHG/stem_hishtaphel.htm#Top">hishtaphel_verb</a>',
    'hithpael_verb': '<a title="Go to grammar page" href="../UHG/stem_hithpael.htm#Top">hithpael_verb</a>',
    'hithpalpel_verb': '<a title="Go to grammar page" href="../UHG/stem_hithpalpel.htm#Top">hithpalpel_verb</a>',
    'hithpoel_verb': '<a title="Go to grammar page" href="../UHG/stem_hithpoel.htm#Top">hithpoel_verb</a>',
    'hithpolel_verb': '<a title="Go to grammar page" href="../UHG/stem_hithpolel.htm#Top">hithpolel_verb</a>',
    'hophal_verb': '<a title="Go to grammar page" href="../UHG/stem_hophal.htm#Top">hophal_verb</a>',
    'hothpaal_verb': '<a title="Go to grammar page" href="../UHG/stem_hothpaal.htm#Top">hothpaal_verb</a>',
    'niphal_verb': '<a title="Go to grammar page" href="../UHG/stem_niphal.htm#Top">niphal_verb</a>',
    'nithpael_verb': '<a title="Go to grammar page" href="../UHG/stem_nithpael.htm#Top">nithpael_verb</a>',
    'pealal_verb': '<a title="Go to grammar page" href="../UHG/stem_pealal.htm#Top">pealal_verb</a>',
    'piel_verb': '<a title="Go to grammar page" href="../UHG/stem_piel.htm#Top">piel_verb</a>',
    'pilel_verb': '<a title="Go to grammar page" href="../UHG/stem_pilel.htm#Top">pilel_verb</a>',
    'pilpel_verb': '<a title="Go to grammar page" href="../UHG/stem_pilpel.htm#Top">pilpel_verb</a>',
    'poel_verb': '<a title="Go to grammar page" href="../UHG/stem_poel.htm#Top">poel_verb</a>',
    'polal_verb': '<a title="Go to grammar page" href="../UHG/stem_polal.htm#Top">polal_verb</a>',
    'polel_verb': '<a title="Go to grammar page" href="../UHG/stem_polel.htm#Top">polel_verb</a>',
    'polpal_verb': '<a title="Go to grammar page" href="../UHG/stem_polpal.htm#Top">polpal_verb</a>',
    'pual_verb': '<a title="Go to grammar page" href="../UHG/stem_pual.htm#Top">pual_verb</a>',
    'pulal_verb': '<a title="Go to grammar page" href="../UHG/stem_pulal.htm#Top">pulal_verb</a>',
    'qal_verb': '<a title="Go to grammar page" href="../UHG/stem_qal.htm#Top">qal_verb</a>',
    'qal_passive_verb': '<a title="Go to grammar page" href="../UHG/stem_qal_passive.htm#Top">qal_passive_verb</a>',
    'tiphil_verb': '<a title="Go to grammar page" href="../UHG/stem_tiphil.htm#Top">tiphil_verb</a>',
}
HEBREW_CONJUGATION_TYPE_TABLE = { # Maps verb conjugation types (from OSHB_VERB_CONJUGATION_TYPE_DICT) to UHG links
    'perfect_(<i>qatal</i>)': '<a title="Go to grammar page" href="../UHG/verb_perfect.htm#Top">perfect_(<i>qatal</i>)</a>',
    'sequential_perfect_(<i>weqatal</i>)': '<a title="Go to grammar page" href="../UHG/verb_sequential_perfect.htm#Top">sequential_perfect_(<i>weqatal</i>)</a>',
    'imperfect_(<i>yiqtol</i>)': '<a title="Go to grammar page" href="../UHG/verb_imperfect.htm#Top">imperfect_(<i>yiqtol</i>)</a>',
    'sequential_imperfect_(<i>wayyiqtol</i>)': '<a title="Go to grammar page" href="../UHG/verb_sequential_imperfect.htm#Top">sequential_imperfect_(<i>wayyiqtol</i>)</a>',
    'cohortative': '<a title="Go to grammar page" href="../UHG/verb_cohortative.htm#Top">cohortative</a>',
    'jussive': '<a title="Go to grammar page" href="../UHG/verb_jussive.htm#Top">jussive</a>',
    'imperative': '<a title="Go to grammar page" href="../UHG/verb_imperative.htm#Top">imperative</a>',
    'active_participle': '<a title="Go to grammar page" href="../UHG/participle_active.htm#Top">active_participle</a>',
    'passive_participle': '<a title="Go to grammar page" href="../UHG/participle_passive.htm#Top">passive_participle</a>',
    'infinitive_absolute': '<a title="Go to grammar page" href="../UHG/infinitive_absolute.htm#Top">infinitive_absolute</a>',
    'infinitive_construct': '<a title="Go to grammar page" href="../UHG/infinitive_construct.htm#Top">infinitive_construct</a>',
}
HEBREW_PERSON_TYPE_TABLE = { # Maps person names (from OSHB_PERSON_DICT) to UHG links
    'first': '<a title="Go to grammar page" href="../UHG/person_first.htm#Top">first</a>',
    'second': '<a title="Go to grammar page" href="../UHG/person_second.htm#Top">second</a>',
    'third': '<a title="Go to grammar page" href="../UHG/person_third.htm#Top">third</a>',
}
HEBREW_GENDER_TYPE_TABLE = { # Maps gender names (from OSHB_GENDER_DICT) to UHG links
    'both': '<a title="Go to grammar page" href="../UHG/gender_both.htm#Top">both</a>',
    'common': '<a title="Go to grammar page" href="../UHG/gender_common.htm#Top">common</a>',
    'feminine': '<a title="Go to grammar page" href="../UHG/gender_feminine.htm#Top">feminine</a>',
    'masculine': '<a title="Go to grammar page" href="../UHG/gender_masculine.htm#Top">masculine</a>',
}
HEBREW_PRONOUN_TYPE_TABLE = { # Maps pronoun types (from OSHB_PRONOUN_DICT) to UHG links
    'demonstrative_pronoun': '<a title="Go to grammar page" href="../UHG/pronoun_demonstrative.htm#Top">demonstrative_pronoun</a>',
    'indefinite_pronoun': '<a title="Go to grammar page" href="../UHG/pronoun_indefinite.htm#Top">indefinite_pronoun</a>',
    'interrogative_pronoun': '<a title="Go to grammar page" href="../UHG/pronoun_interrogative.htm#Top">interrogative_pronoun</a>',
    'personal_pronoun': '<a title="Go to grammar page" href="../UHG/pronoun_personal.htm#Top">personal_pronoun</a>',
    'relative_pronoun': '<a title="Go to grammar page" href="../UHG/pronoun_relative.htm#Top">relative_pronoun</a>',
}
HEBREW_PARTICLE_TYPE_TABLE = { # Maps particle types (from OSHB_PARTICLE_DICT) to UHG links
    'particle': '<a title="Go to grammar page" href="../UHG/particle.htm#Top">particle</a>',
    'affirmation_particle': '<a title="Go to grammar page" href="../UHG/particle_affirmation.htm#Top">affirmation_particle</a>',
    'definite_article': '<a title="Go to grammar page" href="../UHG/particle_definite_article.htm#Top">definite_article</a>',
    'demonstrative_particle': '<a title="Go to grammar page" href="../UHG/particle_demonstrative.htm#Top">demonstrative_particle</a>',
    'direct_object_marker': '<a title="Go to grammar page" href="../UHG/particle_direct_object_marker.htm#Top">direct_object_marker</a>',
    'exhortation_particle': '<a title="Go to grammar page" href="../UHG/particle_exhortation.htm#Top">exhortation_particle</a>',
    'interjection_particle': '<a title="Go to grammar page" href="../UHG/particle_interjection.htm#Top">interjection_particle</a>',
    'interrogative_particle': '<a title="Go to grammar page" href="../UHG/particle_interrogative.htm#Top">interrogative_particle</a>',
    'negative_particle': '<a title="Go to grammar page" href="../UHG/particle_negative.htm#Top">negative_particle</a>',
    'relative_particle': '<a title="Go to grammar page" href="../UHG/particle_relative.htm#Top">relative_particle</a>',
}
HEBREW_SUFFIX_TYPE_TABLE = { # Maps suffix types (from OSHB_SUFFIX_DICT) to UHG links
    'directional_<i>he</i>_suffix': '<a title="Go to grammar page" href="../UHG/suffix_directional_he.htm#Top">directional_<i>he</i>_suffix</a>',
    'paragogic_<i>he</i>_suffix': '<a title="Go to grammar page" href="../UHG/suffix_paragogic_he.htm#Top">paragogic_<i>he</i>_suffix</a>',
    'paragogic_<i>nun</i>_suffix': '<a title="Go to grammar page" href="../UHG/suffix_paragogic_nun.htm#Top">paragogic_<i>nun</i>_suffix</a>',
    'pronominal_suffix': '<a title="Go to grammar page" href="../UHG/suffix_pronominal.htm#Top">pronominal_suffix</a>',
}
HEBREW_ADJECTIVE_TYPE_TABLE = {
    'adjective': '<a title="Go to grammar page" href="../UHG/adjective.htm#Top">adjective</a>',
    'adjective_(cardinal_number)': '<a title="Go to grammar page" href="../UHG/adjective_cardinal_number.htm#Top">adjective_(cardinal_number)</a>',
    'adjective_(gentilic)': '<a title="Go to grammar page" href="../UHG/adjective_gentilic.htm#Top">adjective_(gentilic)</a>',
    'adjective_(ordinal_number)': '<a title="Go to grammar page" href="../UHG/adjective_ordinal_number.htm#Top">adjective_(ordinal_number)</a>',
}
HEBREW_PREPOSITION_TYPE_TABLE = {
    'preposition': '<a title="Go to grammar page" href="../UHG/preposition.htm#Top">preposition</a>',
    'preposition_with_definite_article': '<a title="Go to grammar page" href="../UHG/preposition_definite_article.htm#Top">preposition_with_definite_article</a>',
}
HEBREW_STATE_TYPE_TABLE = {
    'construct': '<a title="Go to grammar page" href="../UHG/state_construct.htm#Top">construct</a>',
    'absolute': '<a title="Go to grammar page" href="../UHG/state_absolute.htm#Top">absolute</a>',
}
HEBREW_NUMBER_TYPE_TABLE = {
    'dual': '<a title="Go to grammar page" href="../UHG/number_dual.htm#Top">dual</a>',
    'plural': '<a title="Go to grammar page" href="../UHG/number_plural.htm#Top">plural</a>',
    'singular': '<a title="Go to grammar page" href="../UHG/number_singular.htm#Top">singular</a>',
}
def tidy_Hebrew_morphology( tHM_rowType:str, tHM_morphology:str ) -> str:
    """
    Tidy a Hebrew (or Aramaic) OSHB morphology code into HTML with links to the UHG grammar pages.
        This is now done in Rust (openbibledata_rust.tidyHebrewMorphology); the OSHB_* and
        HEBREW_*_TYPE_TABLE constants above are still defined here because createParallelVersePages
        imports six of the OSHB_* dicts.
    """
    return openbibledata_rust.tidyHebrewMorphology( tHM_rowType, tHM_morphology )
# end of createOETReferencePages.tidy_Hebrew_morphology


# NOTE: We imported state at the module level so it didn't have to be a parameter
@cache
def get_OET_LV_verse_HTML( level:int, BBB:str, C:str, V:str ) -> str:
    """
    Fetch the native word reference and return it in HTML
        without footnotes or cross-references.
    """
    thisBible = state.preloadedBibles['OET-LV']
    try: portions = thisBible.getPassageData(((BBB,C,V),))
    except KeyError: return ''
    parts = []
    for nativeRef, entries, context in portions:
        text = convertVerseEntryListToHtml(level, 'OET-LV', nativeRef, 'dictVerse', context, entries,
            basicOnly=True, state=state, livenWordLinks=True)
        text = do_OET_LV_HTMLcustomisations(f'DictVerse={nativeRef}', text).replace('<br>', ' ')
        from referencePassages import passageContextHref,_externaliseExcerptJumps
        text = re.sub(r' id="(?:C\d+)?V\d+[a-z]*"','',text)
        text = re.sub(r'href="#V(\d+[a-z]*)"',lambda match:f'href="#C{nativeRef[1]}V{match[1]}"',text)
        text = _externaliseExcerptJumps(text,level,nativeRef[0],'OET-LV',state)
        href = passageContextHref(level,nativeRef,'OET-LV',state)
        label = f'<a data-vref="mapped" href="{href}">OET-LV</a>' if href else 'OET-LV'
        parts.append(f'<p class="LVVerseText"><b>{label}</b>: {text} <small>({nativeRef[0]} {nativeRef[1]}:{nativeRef[2]})</small></p>')
    return ''.join(parts)
# end of createOETReferencePages.get_OET_LV_verse_HTML


@cache
def get_OET_RV_verse_HTML( level:int, BBB:str, C:str, V:str ) -> str:
    """
    Map the native LV word reference to RV, then render every returned portion
        without footnotes or cross-references.
    """
    thisBible = state.preloadedBibles['OET-RV']
    try:
        passage = thisBible.getMappedPassage(state.preloadedBibles['OET-LV'], ((BBB,C,V),), expandGroups=True)
    except (KeyError, VersificationMappingError) as error:
        logging.warning('Reference-page RV alignment unavailable for %s %s:%s: %s', BBB,C,V,error)
        return '<p class="RVVerseText"><b>OET-RV</b>: Passage alignment unavailable.</p>'
    from versification import combinedPassageLabel
    parts = [f'<p class="rem">{label}</p>'] if (label := combinedPassageLabel(passage)) else []
    for nativeRef, entries, context in passage.portions:
        text = convertVerseEntryListToHtml(level, 'OET-RV', nativeRef, 'dictVerse', context, entries,
            basicOnly=True, state=state, livenWordLinks=True)
        text = do_OET_RV_HTMLcustomisations(f'DictVerse={nativeRef}', text)
        from referencePassages import passageContextHref,_externaliseExcerptJumps
        text = re.sub(r' id="(?:C\d+)?V\d+[a-z]*"','',text)
        text = re.sub(r'href="#V(\d+[a-z]*)"',lambda match:f'href="#C{nativeRef[1]}V{match[1]}"',text)
        text = _externaliseExcerptJumps(text,level,nativeRef[0],'OET-RV',state)
        href = passageContextHref(level,nativeRef,'OET-RV',state)
        label = f'<a data-vref="mapped" href="{href}">OET-RV</a>' if href else 'OET-RV'
        parts.append(f'<p class="RVVerseText"><b>{label}</b>: {text} <small>({nativeRef[0]} {nativeRef[1]}:{nativeRef[2]})</small></p>')
    return ''.join(parts)
# end of createOETReferencePages.get_OET_RV_verse_HTML


def get_focused_OET_verse_HTML( level:int, BBB:str, C:str, V:str, wordPath:str|tuple[str,...] ) -> tuple[str,str]:
    """Bold the exact source-word links, including every part of a split English gloss.

    Keep highlighting outside the verse caches: two examples in the same verse can
    focus different occurrences. RV portions may have different verse numbers, but
    their word links still identify the original LV word. Unaligned text stays as is.
    """
    paths = (wordPath,) if isinstance(wordPath,str) else wordPath
    wordLink = re.compile(r'<a\b[^>]*\bhref="[^"<>]*/(?:' + '|'.join(re.escape(path) for path in paths) + ')'
                          + r'#Top"[^>]*>.*?</a>', re.DOTALL)
    return tuple(wordLink.sub(lambda match: f'<b>{match[0]}</b>', verseHtml)
                 for verseHtml in (get_OET_LV_verse_HTML(level, BBB, C, V),
                                   get_OET_RV_verse_HTML(level, BBB, C, V)))


LEMMA_COLOUR_KEY_MARKER = '<!--ColourKey-->' # Lemma pages put the colour key after the main entry


def add_reference_colour_key( pageHtml:str, level:int, *, before:str|None=None ) -> str:
    """Put one colour key before a requested marker, or after the word/lemma page controls."""
    if '<p class="btnBar">' not in pageHtml: return pageHtml # Hebrew punctuation/notes
    usedClasses = {name for classes in re.findall(r'\bclass="([^"]+)"', pageHtml)
                        for name in classes.split()}
    colourKeys = [key for name, key in (GREEK_CASE_CLASS_KEY_DICT | HEBREW_CASE_CLASS_KEY_DICT).items()
                     if name in usedClasses]
    if 'noLinkYet' in usedClasses:
        colourKeys.append('<span class="noLinkYet">grey</span>:word alignment not yet available')
    colourKey = f'''\n<p class="key" id="ColourKey"><b>Key</b>: <button type="button" id="coloursButton" title="Hide grammatical colours" aria-label="Show or hide grammatical colours" onclick="hide_show_colours()">C</button> {', '.join(colourKeys) + '.' if colourKeys else 'No grammatical colours in these examples.'}
<br><b>Bold</b> in each verse marks the word or words linked to that example’s source word, where an alignment is available.
<br><small>Note: Automatic aligning of the <em>OET-RV</em> to the <em>LV</em> is done by some temporary software, hence the <em>RV</em> alignments are incomplete (and may occasionally be wrong). An unbolded RV line may have no alignment for this word.
See the <a href="{'../'*level}OETKey.htm#Top">OET key</a> for other text colours and marks.</small></p>'''
    insertionPoint = (pageHtml.index(before) if before is not None else
                      pageHtml.index('</p>', pageHtml.index('<p class="btnBar">')) + len('</p>'))
    return f'{pageHtml[:insertionPoint]}{colourKey}{pageHtml[insertionPoint:]}'


def _create_Hebrew_word_page_MP( parameters ):
    """
    Multiprocessing version! (forked children inherit our module-level state copy-on-write)

    Parameter is a 6-tuple containing the parameters (WITHOUT state -- use the inherited one).
    Returns a (result, strongsNumbersUsed, hebrewLemmasUsed) 3-tuple because changes that a
        child process makes to the inherited state are lost on exit.
    """
    # fnPrint( DEBUGGING_THIS_MODULE, f"_create_Hebrew_word_page_MP( {parameters} )" )
    # vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  _create_Hebrew_word_page_MP: Loading with {parameters}…" )
    strongsAccumulator, lemmasAccumulator = [], []
    result = create_Hebrew_word_page( *parameters, state, strongsAccumulator, lemmasAccumulator )
    # vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"    Finishing _create_Hebrew_word_page_MP with {parameters} got {result=}." )
    return result, strongsAccumulator, lemmasAccumulator
# end of ESFMBible._create_Hebrew_word_page_MP


used_word_filenames = []
def create_Hebrew_word_pages( level:int, outputFolderPath:Path, state:State ) -> None:
    """
    """
    if BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 5: fnPrint( DEBUGGING_THIS_MODULE, f"create_Hebrew_word_pages( {outputFolderPath}, {state.BibleVersions} )" )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  Checking/Making{'' if not state.TEST_MODE_FLAG or state.ALL_TEST_REFERENCE_PAGES_FLAG else ' up to'} {len(state.OETRefData['word_tables'][HebrewWordFileName])-1:,} Hebrew word pages…" )

    try: os.makedirs( outputFolderPath )
    except FileExistsError: pass # it was already there

    # Now make a page for each Hebrew word (including the note pages)
    numWordPagesMade = 0
    wordLinksForIndex:list[dict] = [] # Successful word pages, with searchable context
    state.OETRefData['usedHebLemmasSet'], state.OETRefData['usedHebStrongsSet'] = set(), set() # Used in next functions to make lemma and Strong's pages
    if BibleOrgSysGlobals.maxProcesses > 9:
        BibleOrgSysGlobals.maxProcesses = ( BibleOrgSysGlobals.maxProcesses * 2 ) // 3 # Reduce this now because we're getting memory issues here
    if BibleOrgSysGlobals.maxProcesses > 1 \
    and not BibleOrgSysGlobals.alreadyMultiprocessing: # Process all the word pages with different processes
        # NOTE: We use an explicit 'fork' context because Python 3.14 changed the default start method
        #        to 'forkserver' which would NOT inherit our huge module-level state (12 GiB of Bibles).
        #        Forked children share that memory copy-on-write, so this costs almost nothing extra.
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  Creating{'' if not state.TEST_MODE_FLAG or state.ALL_TEST_REFERENCE_PAGES_FLAG else ' up to'} {len(state.OETRefData['word_tables'][HebrewWordFileName])-1:,} Hebrew word pages using {BibleOrgSysGlobals.maxProcesses} forked processes…" )
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, "    NOTE: Outputs (including error and warning messages) from various words may be interspersed." )

        parameters, taskMetaList = [], []
        for hh, columns_string in enumerate( state.OETRefData['word_tables'][HebrewWordFileName][1:], start=1 ):
            if not columns_string: continue # a blank line (esp. at end)
            output_filename = getHebrewWordpageFilename( hh, state )
            if DEBUGGING_THIS_MODULE or BibleOrgSysGlobals.debugFlag: # NOTE: This makes the function MUCH slower
                # Check that we're not creating any duplicate filenames (that will then be overwritten)
                assert output_filename not in used_word_filenames, f"Hebrew {hh} {output_filename}"
                used_word_filenames.append( output_filename )
            ref, rowType, _morphemeRowList, _lemmaRowList, _strongs, _morphology, word, noCantillations, _morphemeGlosses, _contextualMorphemeGlosses, _wordGloss, _contextualWordGloss, _glossCapitalisation, _glossPunctuation, _glossOrder, _glossInsert, _role, _nesting, _tags = columns_string.split( '\t' )
            BBB, _CVW = ref.split( '_', 1 )
            if state.TEST_MODE_FLAG and not state.ALL_TEST_REFERENCE_PAGES_FLAG and BBB not in state.TEST_BOOK_LIST:
                continue # In some test modes, we only make the relevant word pages
            hebrewWord = (noCantillations.replace( ',', '' ) # Remove morpheme breaks
                            if noCantillations else word ) # Segs and notes have nothing in the noCantillations field
            parameters.append( (level, hh, hebrewWord, columns_string, outputFolderPath, output_filename) )
            taskMetaList.append( (rowType, hebrewWord, output_filename) )
        assert len(parameters) == len(taskMetaList)
        results = runParallelPages(_create_Hebrew_word_page_MP, parameters,
            taskNames=[str(p[1]) for p in parameters])
        assert len(results) == len(parameters)
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    Collecting{'' if not state.TEST_MODE_FLAG or state.ALL_TEST_REFERENCE_PAGES_FLAG else ' up to'} {len(parameters):,} Hebrew word page results…" )
        for (result, usedStrongsNumbers, usedLemmas), (rowType,hebrewWord,output_filename), parametersForWord in zip( results, taskMetaList, parameters ):
            state.OETRefData['usedHebStrongsSet'].update( usedStrongsNumbers ) # Used in next function to make Strong's pages
            state.OETRefData['usedHebLemmasSet'].update( usedLemmas ) # Used in next function to make lemma pages
            if result:
                if rowType!='seg' and 'note' not in rowType:
                    wordLinksForIndex.append(wordIndexRecord('Heb',output_filename,hebrewWord,parametersForWord[3].split('\t')))
                numWordPagesMade += 1
    else: # no multi-processing
        for hh, columns_string in enumerate( state.OETRefData['word_tables'][HebrewWordFileName][1:], start=1 ):
            if not columns_string: continue # a blank line (esp. at end)
            if numWordPagesMade>0 and hh % 50_000 == 0:
                if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
                    vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"      {numWordPagesMade+1:,} made out of {f'{hh:,} out of ' if hh!=numWordPagesMade+1 else ''}{len(state.OETRefData['word_tables'][HebrewWordFileName])-1:,}…" )
            output_filename = getHebrewWordpageFilename( hh, state )
            if DEBUGGING_THIS_MODULE or BibleOrgSysGlobals.debugFlag: # NOTE: This makes the function MUCH slower
                # Check that we're not creating any duplicate filenames (that will then be overwritten)
                assert output_filename not in used_word_filenames, f"Hebrew {hh} {output_filename}"
                used_word_filenames.append( output_filename )
            ref, rowType, _morphemeRowList, _lemmaRowList, _strongs, _morphology, word, noCantillations, _morphemeGlosses, _contextualMorphemeGlosses, _wordGloss, _contextualWordGloss, _glossCapitalisation, _glossPunctuation, _glossOrder, _glossInsert, _role, _nesting, _tags = columns_string.split( '\t' )
            BBB, _CVW = ref.split( '_', 1 )
            if state.TEST_MODE_FLAG and not state.ALL_TEST_REFERENCE_PAGES_FLAG and BBB not in state.TEST_BOOK_LIST:
                continue # In some test modes, we only make the relevant word pages
            hebrewWord = (noCantillations.replace( ',', '' ) # Remove morpheme breaks
                            if noCantillations else word ) # Segs and notes have nothing in the noCantillations field
            if create_Hebrew_word_page( level, hh, hebrewWord, columns_string, outputFolderPath, output_filename, state ):
                if rowType!='seg' and 'note' not in rowType:
                    wordLinksForIndex.append(wordIndexRecord('Heb',output_filename,hebrewWord,columns_string.split('\t')))
                numWordPagesMade += 1

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f'''    Created {numWordPagesMade:,}{f"/{len(state.OETRefData['word_tables'][HebrewWordFileName])-1:,}" if numWordPagesMade < len(state.OETRefData['word_tables'][HebrewWordFileName])-1 else ''} Hebrew word pages (using {len(state.OETRefData['usedHebLemmasSet']):,} Hebrew lemmas).''' )

    # Create index page for this folder
    filepath = outputFolderPath.joinpath( 'index.htm' )
    wordGroups = groupWordIndex(wordLinksForIndex,transliterate_Hebrew)
    metadata = lexicalIndexMetadata('Hebrew and Aramaic', 'word', len(wordGroups))
    top = makeTop(level, None, 'wordIndex', None, state, metadata=metadata)
    indexHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><span class="selectedBook">Hebrew words index</span> <a href="transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><a href="../HebLem/index.htm#Top">Hebrew lemmas index</a> <a href="../HebLem/transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><a href="../HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="../GrkWrd/index.htm#Top">Greek words index</a> <a href="../GrkWrd/transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><a href="../GrkLem/index.htm#Top">Greek lemmas index</a> <a href="../GrkLem/transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><a href="../GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="../Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <a href="../Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <a href="../Per/index.htm#Top">All people index</a> <a href="../Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="../Stats/index.htm#Top">Bible statistics</a></p>
<h1 id="Top">Hebrew Words Index ({len(wordGroups):,} spellings; {len(wordLinksForIndex):,} occurrences)</h1>
{wordIndex(level,wordGroups,outputFolderPath,metadata=metadata,testMode=state.TEST_MODE_FLAG)}
{makeBottom( level, None, 'wordIndex' )}'''
    assert checkHtml( 'wordIndex', indexHtml )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )

    # Create transliterated index page for this folder
    filepath = outputFolderPath.joinpath( 'transIndex.htm' )
    metadata = lexicalIndexMetadata('Hebrew and Aramaic', 'word', len(wordGroups), transliterated=True)
    top = makeTop(level, None, 'wordIndex', None, state, metadata=metadata)
    indexHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><a href="index.htm">Hebrew words index</a> <span class="selectedBook">Transliterated Hebrew words index</span></p>
<p class="note"><a href="../HebLem/index.htm#Top">Hebrew lemmas index</a> <a href="../HebLem/transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><a href="../HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="../GrkWrd/index.htm#Top">Greek words index</a> <a href="../GrkWrd/transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><a href="../GrkLem/index.htm#Top">Greek lemmas index</a> <a href="../GrkLem/transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><a href="../GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="../Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <a href="../Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <a href="../Per/index.htm#Top">All people index</a> <a href="../Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="../Stats/index.htm#Top">Bible statistics</a></p>
<h1 id="Top">Transliterated Hebrew Words Index ({len(wordGroups):,} spellings; {len(wordLinksForIndex):,} occurrences)</h1>
{wordIndex(level,wordGroups,outputFolderPath,transliterated=True,metadata=metadata,testMode=state.TEST_MODE_FLAG)}
{makeBottom( level, None, 'wordIndex' )}'''
    assert checkHtml( 'wordIndex', indexHtml )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )
# end of createOETReferencePages.create_Hebrew_word_pages


GLOSS_TYPE_STRING_DICT = {'cWG':'contextual word gloss',
                    'wG':'word gloss',
                    'cMGs':'contextual morpheme glosses',
                    'mGs':'morpheme glosses'}
def create_Hebrew_word_page( level:int, hh:int, hebrewWord:str, columns_string:str, outputFolderPath:Path, word_output_filename:Path, state:State,
                            usedStrongsAccumulator:list[int]|None=None, usedLemmasAccumulator:list[str]|None=None ) -> bool:
    """
    If the two accumulators are supplied (multiprocessing mode), used Strong's numbers / Hebrew lemmas
        are appended to them (and merged into state by the parent process)
        instead of being added directly to the state sets (which child changes would be lost).
    """
    if BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 5: fnPrint( DEBUGGING_THIS_MODULE, f"create_Hebrew_word_page( {level}, {hh}, {hebrewWord}, ..., {word_output_filename} ... )" )
    # dPrint( 'Normal' if BibleOrgSysGlobals.alreadyMultiprocessing else 'Verbose', DEBUGGING_THIS_MODULE, f"Word {hh}: {columns_string}" )
    assert hebrewWord
    # print( f"create_Hebrew_word_page( ..., {hh}, {hebrewWord}, ..., {word_output_filename} ... )" )

    usedRoleLetters, usedMorphologies = set(), set()
    # dPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  Got '{columns_string}' for '{word_output_filename}'" )
    ref, rowType, morphemeRowList, lemmaRowList, strongs, morphology, word, noCantillations, morphemeGlosses, contextualMorphemeGlosses, wordGloss, contextualWordGloss, glossCapitalisation, glossPunctuation, glossOrder, glossInsert, role, nesting, tagsStr = columns_string.split( '\t' )

    BBB, CVW = ref.split( '_', 1 )
    assert not state.TEST_MODE_FLAG or state.ALL_TEST_REFERENCE_PAGES_FLAG or BBB in state.TEST_BOOK_LIST
    # if state.TEST_MODE_FLAG and not state.ALL_TEST_REFERENCE_PAGES_FLAG and BBB not in state.TEST_BOOK_LIST:
    #     return False # In some test modes, we only make the relevant word pages
    C, VW = CVW.split( ':', 1 )
    V, W = VW.split( 'w', 1 ) if 'w' in VW else (VW, '') # Segs and Notes don't have word numbers
    ourTidyBBB = getOETTidyBBB( BBB )
    ourTidyBBBwithNotes = getOETTidyBBB( BBB, addNotes=True )
    ourTidyBbb = getOETTidyBBB( BBB, titleCase=True )
    ourTidyBbbWithNotes = getOETTidyBBB( BBB, titleCase=True, addNotes=True )
    OSISbookCode = bos_books_codes_py.bos_to_osis_book_code( BBB )

    isMultipleLemmas = ',' in lemmaRowList
    # print( f"{ref} '{rowType}' ({lemmaRowList}) got '{word}' ({noCantillations}) morphology='{morphology}'" )
    wordGloss = wordGloss.replace( '=', '_' )
    # NOTE: segs don't have glosses, plus some glosses might be missing
    gloss = contextualWordGloss if contextualWordGloss else wordGloss if wordGloss else contextualMorphemeGlosses if contextualMorphemeGlosses else morphemeGlosses
    chosenGlossType = 'cWG' if contextualWordGloss else 'wG' if wordGloss else 'cMGs' if contextualMorphemeGlosses else 'mGs'
    gloss = convert_Hebrew_word_gloss_spans( gloss.replace(',',', ').replace('</','PRoTecT').replace('/', ' / ').replace('PRoTecT', '</') ) # looks much nicer
    # NOT TRUE assert rowType in ('seg',) or gloss, f"{ref=} {rowType=} {morphemeRowList=} {lemmaRowList=} {strongs=} {morphology=} {word=} {noCantillations=} {morphemeGlosses=} {contextualMorphemeGlosses=} {wordGloss=} {contextualWordGloss=} {glossCapitalisation=} {glossPunctuation=} {glossOrder=} {glossInsert=} {role=} {nesting=} {tags=}"
    if isMultipleLemmas:
        if contextualMorphemeGlosses:
            mainGlossWord = sorted(contextualMorphemeGlosses.replace('/',',').split( ',' ), key=len)[-1]
            # print( f"{ref} {mainGlossWord=} fromA {contextualMorphemeGlosses}" )
        elif morphemeGlosses:
            mainGlossWord = sorted(morphemeGlosses.replace('/',',').split( ',' ), key=len)[-1]
            # print( f"{ref} {mainGlossWord=} fromB {morphemeGlosses}" )
        else: mainGlossWord = gloss
    else: mainGlossWord = gloss

    tidyMorphologyFields = translationFields = capsField = ''
    if rowType!='seg' and 'note' not in rowType:
        # it's a proper Hebrew (or Aramaic) word
        assert morphemeRowList.count(',') == strongs.count(',') == morphology.count(',') == word.count(',') == noCantillations.count(',')
        tidyMorphologyFields = tidy_Hebrew_morphology( rowType, morphology )

        if gloss:
            translationFields = f'''{GLOSS_TYPE_STRING_DICT[chosenGlossType]}=‘<b>{gloss[0].upper() if glossCapitalisation=='S' else gloss[0]}{gloss[1:]}</b>’'''
            for extraGlossType,extraGlossString in (('cWG',contextualWordGloss),('wG',wordGloss),('cMGs',contextualMorphemeGlosses),('mGs',morphemeGlosses)):
                if extraGlossType != chosenGlossType and extraGlossString:
                    extraGlossTypeString = 'possible word glosses' if extraGlossType=='wG' and '/' in extraGlossString \
                                                            else GLOSS_TYPE_STRING_DICT[extraGlossType]
                    extraGlossString = convert_Hebrew_word_gloss_spans( extraGlossString.replace(',',', ').replace('</','PRoTecT').replace('/', ' / ').replace('PRoTecT', '</') ) # looks much nicer
                    translationFields = f'''{translationFields} {extraGlossTypeString}=‘<b>{extraGlossString[0].upper() if glossCapitalisation=='S' else extraGlossString[0]}{extraGlossString[1:]}</b>’'''
            # translationFields = translationFields ???
        else:
            translationFields = '<small>Oops, <a href="https://GitHub.com/Clear-Bible/macula-hebrew/issues/121">no gloss available</a>!</small>'
            logging.error( f"create_Hebrew_word_page: {ref} {rowType} No gloss available for '{word}'" )
            # print( f"create_Hebrew_word_pages: {ref} {rowType=} No gloss available for {word=} {role=}" )
            # print( f"  {morphemeGlosses=} {contextualMorphemeGlosses=} {wordGloss=} {contextualWordGloss=}")
            gloss = '???'
        if glossCapitalisation:
            capsField = f' <small>(Caps={glossCapitalisation})</small>'

    transliterationBit = f" ({transliterate_Hebrew(noCantillations.replace(',',', '))})" if noCantillations else ''

    strongsLinks = ''
    for originalStrongsBit in strongs.split( ',' ):
        possibleStrongsNumber = originalStrongsBit
        if ' ' in possibleStrongsNumber:
            if possibleStrongsNumber[-2] == ' ' and possibleStrongsNumber[-1] in 'abcdef':
                possibleStrongsNumber = possibleStrongsNumber[:-2] # Remove suffix
            else:
                logging.critical( f"create_Hebrew_word_page {BBB} {C}:{V}w{W} {gloss=} {possibleStrongsNumber=} from {strongs=}" )
        if possibleStrongsNumber.isdigit():
            # strongsLinks = f'''{strongsLinks}{', ' if strongsLinks else ''}<a title="Goes to Strong's dictionary" href="https://BibleHub.com/hebrew/{possibleStrongsNumber}.htm">{originalStrongsBit}</a>'''
            strongsLinks = f'''{strongsLinks}{', ' if strongsLinks else ''}<a title="Goes to Strong\'s dictionary" href="{'../'*level}ref/HebStrng/H{possibleStrongsNumber}.htm#Top">{originalStrongsBit}</a>'''
            if usedStrongsAccumulator is not None:
                usedStrongsAccumulator.append( int(possibleStrongsNumber) ) # Parent merges into state.OETRefData['usedHebStrongsSet'] (multiprocessing mode)
            else:
                state.OETRefData['usedHebStrongsSet'].add( int(possibleStrongsNumber) ) # Used in next function to make Strong's pages
        elif possibleStrongsNumber: # things like c, m, or b
            strongsLinks = f'''{strongsLinks}{', ' if strongsLinks else ''}{originalStrongsBit}'''
    StrongsBit = f' Strong\'s={strongsLinks}' if strongsLinks else ''

    # Add pointers to people, locations, etc.
    semanticExtras = ''
    if tagsStr:
        for semanticTag in tagsStr.split( ';' ):
            tagPrefix, tag = semanticTag[0], semanticTag[1:]
            # print( f"{BBB} {C}:{V} '{semanticTag}' from {tagsStr=}" )
            if tagPrefix == 'P':
                semanticExtras = f'''{semanticExtras}{' ' if semanticExtras else ''}Person=<a title="View person details" href="../Per/{tag}.htm#Top">{tag}</a>'''
            elif tagPrefix == 'L':
                semanticExtras = f'''{semanticExtras}{' ' if semanticExtras else ''}Location=<a title="View place details" href="../Loc/{tag}.htm#Top">{tag}</a>'''
            elif tagPrefix == 'Y':
                year = tag
                semanticExtras = f'''{semanticExtras}{' ' if semanticExtras else ''}Year={year}{' AD' if int(year)>0 else ''}'''
            elif tagPrefix == 'T':
                semanticExtras = f'''{semanticExtras}{' ' if semanticExtras else ''}TimeSeries={tag}'''
            elif tagPrefix == 'E':
                semanticExtras = f'''{semanticExtras}{' ' if semanticExtras else ''}Event={tag}'''
            elif tagPrefix == 'G':
                semanticExtras = f'''{semanticExtras}{' ' if semanticExtras else ''}Group={tag}'''
            elif tagPrefix == 'F':
                semanticExtras = f'''{semanticExtras}{' ' if semanticExtras else ''}Referred to from <a title="Go to referent word" href="{tag}.htm#Top">Word #{tag}</a>'''
            elif tagPrefix == 'R':
                semanticExtras = f'''{semanticExtras}{' ' if semanticExtras else ''}Refers to <a title="Go to referred word" href="{tag}.htm#Top">Word #{tag}</a>'''
            else:
                logging.critical( f"Unknown '{tagPrefix}' word tag in {n}: {columns_string}")
                unknownTag
    lemmaLinksList = []
    for lemmaRowNumberStr in lemmaRowList.split( ',' ):
        # print( f"{lemmaRowNumberStr=}" )
        try: lemmaRowNumber = int(lemmaRowNumberStr)
        except ValueError: continue # could be empty string or '<<<MISSING>>>'
        lemmaHebrew = state.OETRefData['OTHebLemmaList'][lemmaRowNumber]
        if usedLemmasAccumulator is not None:
            usedLemmasAccumulator.append( lemmaHebrew ) # Parent merges into state.OETRefData['usedHebLemmasSet'] (multiprocessing mode)
        else:
            state.OETRefData['usedHebLemmasSet'].add( lemmaHebrew ) # Used in next function to make lemma pages
        lemmaTrans = state.OETRefData['OTTransLemmaList'][lemmaRowNumber]
        lemmaLinksList.append( f'<a title="View Hebrew lemma" href="../HebLem/{lemmaTrans}.htm#Top">‘{lemmaHebrew}’</a>' )
    lemmaLinksStr = ( f'''Lemmas=<b>{', '.join(lemmaLinksList)}</b>''' if isMultipleLemmas else f'Lemma=<b>{lemmaLinksList[0]}</b>' ) if lemmaLinksList else ''
    # print( f"{len(state.OETRefData['OTLemmaOETGlossesDict'])=} {noCantillations=} {state.OETRefData['OTLemmaOETGlossesDict'][noCantillations]=}")
    lemmaGlossesList = sorted( state.OETRefData['OTLemmaOETGlossesDict'][noCantillations] )
    try: lemmaGlossesList.remove( '' ) # TODO: Check how this gets in there
    except ValueError: pass
    # print( f"{len(lemmaGlossesList)=}"); assert False, "We want to stop here"

    numWordOETGlossesList = len( state.OETRefData['OTFormOETGlossesDict'][(hebrewWord,morphology)] )
    wordOETGlossesStrList = [f'‘<b>{wordGloss}</b>’({state.OETRefData['OTFormOETGlossesCountDict'][(hebrewWord,morphology,wordGloss)]:,})'
                        for wordGloss in sorted( state.OETRefData['OTFormOETGlossesDict'][(hebrewWord,morphology)], key=lambda wg: -state.OETRefData['OTFormOETGlossesCountDict'][(hebrewWord,morphology,wg)] ) ]

    # Make the navigation links for the top of the page
    prevN = nextN = None
    if hh > 1:
        if state.TEST_MODE_FLAG and not state.ALL_TEST_REFERENCE_PAGES_FLAG:
            for nN in range( hh-1, 0, -1 ):
                nWordRef = state.OETRefData['word_tables'][HebrewWordFileName][nN].split( '\t', 1 )[0]
                nBBB = nWordRef.split( '_', 1 )[0]
                if nBBB in state.TEST_BOOK_LIST:
                    prevN = nN
                    break
        else: prevN = hh-1
    if hh<len(state.OETRefData['word_tables'][HebrewWordFileName])-1:
        if state.TEST_MODE_FLAG and not state.ALL_TEST_REFERENCE_PAGES_FLAG:
            for nN in range( hh+1, len(state.OETRefData['word_tables'][HebrewWordFileName]) ):
                nWordRef = state.OETRefData['word_tables'][HebrewWordFileName][nN].split( '\t', 1 )[0]
                nBBB = nWordRef.split( '_', 1 )[0]
                if nBBB in state.TEST_BOOK_LIST:
                    nextN = nN
                    break
        else: nextN = hh+1
    prevLink = f'<b><a title="Previous word" href="{getHebrewWordpageFilename(prevN,state)}#Top">←</a></b> ' if prevN is not None else ''
    nextLink = f' <b><a title="Next word" href="{getHebrewWordpageFilename(nextN,state)}#Top">→</a></b>' if nextN else ''
    oetLink = f''' <a title="Read passage in OET" href="{'../'*level}OET/byC/{BBB}_C{C}.htm#C{C}V{V}">{ourTidyBbbWithNotes}{NARROW_NON_BREAK_SPACE}{C}</a>'''
    parallelLink = f''' <b><a title="View verse in many parallel versions" href="{'../'*level}par/{BBB}/C{C}V{V}.htm#Top">║</a></b>'''
    interlinearLink = f''' <b><a title="View interlinear verse word-by-word" href="{'../'*level}ilr/{BBB}/C{C}V{V}.htm#Top">═</a></b>''' if BBB in state.booksToLoad['OET'] else ''
    rowTypeField = '‘Ketiv’ (marginal note on original)' if rowType=='K' else 'Aramaic ‘ketiv’ (marginal note on original)' if rowType=='AK' else 'Segment punctuation' if rowType=='seg' else 'Aramaic' if rowType=='A' else rowType.title() if 'note' in rowType else rowType
    hebrewWordTitle = rowTypeField if rowType=='seg' or 'note' in rowType else hebrewWord # f'{hebrewWord}\u202d' # unicode LRO
    buttonBar = '' if rowType=='seg' or 'note' in rowType else f'\n<p class="btnBar"><button type="button" id="wordsButton" title="Hide/Show word lines" onclick="hide_show_words()">Hide words</button> <button type="button" id="versesButton" title="Hide/Show verse lines" onclick="hide_show_verses()">Hide verses</button></p>'

    focusedVerses = ''
    if rowType!='seg' and 'note' not in rowType and (not state.TEST_MODE_FLAG or BBB in state.preloadedBibles['OET-RV']):
        focusedVerses = '\n'.join(get_focused_OET_verse_HTML(
            level, BBB, C, V, f'HebWrd/{getHebrewWordpageFilename(hh,state)}'))
    word_output_filenames = {'words':f'words/{word_output_filename}', 'verses':f'verses/{word_output_filename}','both':f'both/{word_output_filename}' }
    wordsHtml = f'''<h2>Open English Translation (OET)</h2>\n<h1 id="Top">Hebrew wordlink #{hh}</h1>{f"{NEWLINE}<h2>{rowTypeField}</h2>" if rowTypeField else ''}
<p class="pgNav">{prevLink}<b>{hebrewWordTitle}</b> <a title="Go to Hebrew word index" href="index.htm">⌂</a>{nextLink}{oetLink}{parallelLink}{interlinearLink}</p>{buttonBar}
<p class="link"><a title="Go to Open Scriptures Hebrew verse page" href="https://hb.OpenScriptures.org/structure/OshbVerse/index.html?b={OSISbookCode}&c={C}&v={V}">OSHB {ourTidyBbbWithNotes} {C}:{V}</a> <b>{hebrewWord}</b>{transliterationBit}{StrongsBit} {lemmaLinksStr}
<br> {translationFields}{capsField if state.TEST_MODE_FLAG else ''}
<br> {tidyMorphologyFields}{f'{NEWLINE}<br>  {semanticExtras}' if semanticExtras else ''}</p>{f'{NEWLINE}{focusedVerses}' if focusedVerses else ''}
<p class="note" id="CompanionWebsiteNote"><small>Note: These word pages enable you to click through to the <a href="https://hb.OpenScriptures.org">Open Scriptures Hebrew Bible</a> (OSHB) that the <em>Open English Translation</em> Old Testament is translated from.
The OSHB is based on the <a href="https://www.Tanach.us/Tanach.xml">Westminster Leningrad Codex</a> (WLC).
(We are still searching for a digitized facsimile of the Leningradensis manuscript that we can easily link to. See <a href="https://www.AnimatedHebrew.com/mss/index.html#leningrad">this list</a> and <a href="https://archive.org/details/Leningrad_Codex/">this archive</a> for now.)
This is all part of the commitment of the <em>Open English Translation</em> team to be transparent about all levels of the Bible translation process right back to the original manuscripts.</small></p>'''
    assert '\\' not in wordsHtml, f"{wordsHtml=}"
    assert not wordsHtml.endswith('\n'), f"{wordsHtml=}"

    if rowType!='seg' and 'note' not in rowType:
        other_count = 0
        thisWordNumberList = state.OETRefData['OTFormUsageDict'][(hebrewWord,morphology)]
        wordsHtml += wordOccurrenceBrowseLink(level,'Heb',columns_string.split('\t'),state)
        wordsHtml += lexicalResourceLinks(level,'Heb',state,wordFields=columns_string.split('\t')) # Below the note (like Greek word pages)
        if numWordOETGlossesList > 1:
            wordGlossesStr = convert_Hebrew_word_gloss_spans( ', '.join(wordOETGlossesStrList) )
            assert '\\' not in wordGlossesStr
        if len(thisWordNumberList) > 150: # too many to list
            maxWordsToShow = 50
            wordsHtml = f'{wordsHtml}\n<h2>Showing the first {maxWordsToShow} out of {len(thisWordNumberList):,} uses of this word form {hebrewWord} <small>({tidyMorphologyFields})</small> in the Hebrew originals</h2>'
            if numWordOETGlossesList > 1:
                wordsHtml = f'''{wordsHtml}\n<p class="summary">In the <em>OET-LV</em>, the word form ‘{hebrewWord}’ <small>({tidyMorphologyFields})</small> has {numWordOETGlossesList:,} different glosses: {wordGlossesStr}.</p>'''
                # if wordVLTGlossesList != wordOETGlossesList:
                #     wordsHtml = f'''{wordsHtml}\n<p class="summary"><small>(In the VLT, the word form ‘{hebrewWord}’ <small>({tidyMorphologyField})</small> has {len(wordVLTGlossesList):,} different glosses: ‘<b>{"</b>’, ‘<b>".join(wordVLTGlossesList)}</b>’)</small>.</p>'''
            else:
                # assert wordOETGlossesList == [gloss], f"{wordOETGlossesList}  vs {[gloss]}"
                # if not gloss: print( f"NO GLOSS {ref=} {rowType=} {morphemeRowList=} {lemmaRowList=} {strongs=} {morphology=} {word=} {noCantillations=} {morphemeGlosses=} {contextualMorphemeGlosses=} {wordGloss=} {contextualWordGloss=} {glossCapitalisation=} {glossPunctuation=} {glossOrder=} {glossInsert=} {role=} {nesting=} {tags=}" )
                wordsHtml = f'{wordsHtml}\n<p class="summary">In the <em>OET-LV</em>, the word form ‘{hebrewWord}’ <small>({tidyMorphologyFields})</small> is always and only glossed as ‘<b>{gloss}</b>’.</p>'
                # if VLTGlossWordsStr != gloss:
                #     wordsHtml = f'{wordsHtml}\n<p class="summary"><small>(In the VLT, the word form ‘{hebrewWord}’ <small>({tidyMorphologyField})</small> was always and only glossed as ‘<b>{VLTGlossWordsStr}</b>’)</small>.</p>'
        else: # we can list all uses of the word
            maxWordsToShow = 150
            if len(thisWordNumberList) == 1:
                wordsHtml = f'{wordsHtml}\n<h2>Only use of this word form ‘{hebrewWord}’ <small>({tidyMorphologyFields})</small> in the Hebrew originals</h2>'
                # hebLemmaWordRowsList = state.OETRefData['OTLemmaRowNumbersDict'][noCantillations]
                # lemmaFormsList = sorted( state.OETRefData['OTLemmaFormsDict'][noCantillations] )
                # if len(hebLemmaWordRowsList) == 1:
                #     # print( f"{ref} '{hebrew}' ({glossWords}) {noCantillations=} {hebLemmaWordRowsList=} {lemmaFormsList=} {morphemeGlossesList=}" )
                #     assert len(lemmaFormsList) == 1
                #     assert len(morphemeGlossesList) == 1
                #     html = f'''{html.replace(morphemeLink, f'{morphemeLink}<sup>*</sup>')}\n<p class="note"><sup>*</sup>Note: This is also the only occurrence of the word root <small>(lemma)</small> '{lemma}' in the Hebrew originals.</p>'''
            elif len(thisWordNumberList) > 1:
                wordsHtml = f'{wordsHtml}\n<h2>All uses ({len(thisWordNumberList):,}) of this word form {hebrewWord} <small>({tidyMorphologyFields})</small> in the Hebrew originals</h2>'
            if numWordOETGlossesList > 1:
                wordsHtml = f'''{wordsHtml}\n<p class="summary">In the <em>OET-LV</em>, the word form ‘{hebrewWord}’ <small>({tidyMorphologyFields})</small> has {numWordOETGlossesList:,} different glosses: {wordGlossesStr}.</p>'''
                # if wordVLTGlossesList != wordOETGlossesList:
                #     wordsHtml = f'''{wordsHtml}\n<p class="summary"><small>(In the VLT, the word form ‘{hebrewWord}’ <small>({tidyMorphologyField})</small> has {len(wordVLTGlossesList):,} different glosses: ‘<b>{"</b>’, ‘<b>".join(wordVLTGlossesList)}</b>’)</small>.</p>'''
            else:
                # assert wordOETGlossesList == [gloss], f"{n} {BBB} {C}:{V} {hebrewWord=} {morphology=}: {wordOETGlossesList}  vs {[gloss]}"
                wordsHtml = f'{wordsHtml}\n<p class="summary">In the <em>OET-LV</em>, the word form ‘{hebrewWord}’ <small>({tidyMorphologyFields})</small> is always and only glossed as ‘<b>{gloss}</b>’.</p>'
                # if formattedVLTGlossWords != gloss:
                #     wordsHtml = f'{wordsHtml}\n<p class="summary"><small>(In the VLT, the word form ‘{hebrewWord}’ <small>({tidyMorphologyField})</small> was always and only glossed as ‘<b>{formattedVLTGlossWords}</b>’)</small>.</p>'
        wordsHtml = f'''{wordsHtml}\n{rvRenderingsSummaryHtml(thisWordNumberList, state.OETRefData['OETRVRenderings'].get(HebrewWordFileName,{}), f'the word form ‘{hebrewWord}’ <small>({tidyMorphologyFields})</small>')}'''
        displayCounter = 0 # Don't use enumerate on the next line, because there is a condition inside the loop
        for oN in thisWordNumberList:
            # if oN==hh: continue # don't duplicate the word we're making the page for
            # print( f"HERE: ({len(state.OETRefData['word_tables'][wordFileName][oN].split( TAB ))}) {state.OETRefData['word_tables'][wordFileName][oN]}")
            oWordRef, oRowType, oMorphemeRowList, oLemmaRowList, oStrongs, oMorphology, oWord, oNoCantillations, oMorphemeGlosses, oContextualMorphemeGlosses, oWordGloss, oContextualWordGloss, oGlossCapitalisation, oGlossPunctuation, oGlossOrder, oGlossInsert, oRole, oNesting, oTags = state.OETRefData['word_tables'][HebrewWordFileName][oN].split( '\t' )
            oWordGloss = oWordGloss.replace( '=', '_' )
            # oHebrewWord = (oNoCantillations.replace( ',', '' ) # Remove morpheme breaks
            #                 if oNoCantillations else oWord ) # Segs and notes have nothing in the noCantillations field
            oGloss = convert_Hebrew_word_gloss_spans( oContextualWordGloss if oContextualWordGloss else oWordGloss if oWordGloss else oContextualMorphemeGlosses if oContextualMorphemeGlosses else oMorphemeGlosses )
            oChosenGlossType = 'cWG' if oContextualWordGloss else 'wG' if oWordGloss else 'cMGs' if oContextualMorphemeGlosses else 'mGs'
            oTranslation = '<small>(no English gloss here)</small>' if not oGloss or oGloss=='-' \
                                else f'''{GLOSS_TYPE_STRING_DICT[oChosenGlossType]}=‘<b>{oGloss}</b>’'''
            for oExtraGlossType,oExtraGlossString in (('cWG',oContextualWordGloss),('wG',oWordGloss),('cMGs',oContextualMorphemeGlosses),('mGs',oMorphemeGlosses)):
                if oExtraGlossType != oChosenGlossType and oExtraGlossString:
                    oExtraGlossTypeString = 'possible word glosses' if oExtraGlossType=='wG' and '/' in oExtraGlossString \
                                                            else GLOSS_TYPE_STRING_DICT[oExtraGlossType]
                    oExtraGlossString = tidy_Hebrew_lemma_gloss( oExtraGlossString )
                    oTranslation = f'''{oTranslation} {oExtraGlossTypeString}=‘<b>{oExtraGlossString}</b>’'''
            oTranslation = oTranslation.replace(',',', ').replace('</','PRoTecT').replace('/', ' / ').replace('PRoTecT', '</') # looks much nicer
            oBBB, oCVW = oWordRef.split( '_', 1 )
            oC, oVW = oCVW.split( ':', 1 )
            oV, oW = oVW.split( 'w', 1 )
            oTidyBBB = getOETTidyBBB( oBBB )
            oTidyBBBwithNotes = getOETTidyBBB( oBBB, addNotes=True )
            oOSISbookCode = bos_books_codes_py.bos_to_osis_book_code( oBBB )
            oOET_LV_verse_HTML = oOET_RV_verse_HTML = None
            if not state.TEST_MODE_FLAG or oBBB in state.preloadedBibles['OET-RV']:
                oOET_LV_verse_HTML, oOET_RV_verse_HTML = get_focused_OET_verse_HTML(
                    level, oBBB, oC, oV, f'HebWrd/{getHebrewWordpageFilename(oN,state)}' )
            # print( f"   {oBBB} {oC}:{oV} {oOET_RV_verse_HTML=}")
            wordsHtml = f'''{wordsHtml}\n<p class="wordLine"><a title="View OET {oTidyBBB} text" href="{'../'*level}OET/byC/{oBBB}_C{oC}.htm#C{oC}V{oV}">{oTidyBBBwithNotes} {oC}:{oV}</a>''' \
f''' {oTranslation} <a title="Go to Open Scriptures Hebrew verse page" href="https://hb.OpenScriptures.org/structure/OshbVerse/index.html?b={oOSISbookCode}&c={oC}&v={oV}">OSHB {oTidyBBBwithNotes} {oC}:{oV} word {oW}</a></p>{f'\n{oOET_LV_verse_HTML}' if oOET_LV_verse_HTML else ''}{f'\n{oOET_RV_verse_HTML}' if oOET_RV_verse_HTML else ''}''' \
            if not state.TEST_MODE_FLAG or oBBB in state.preloadedBibles['OET-RV'] else \
            f'''{wordsHtml}\n<p class="wordLine">{oTidyBBBwithNotes} {oC}:{oV}''' \
f''' {oTranslation} <a title="Go to Open Scriptures Hebrew verse page" href="https://hb.OpenScriptures.org/structure/OshbVerse/index.html?b={oOSISbookCode}&c={oC}&v={oV}">OSHB {oTidyBBBwithNotes} {oC}:{oV} word {oW}</a></p>{f'\n{oOET_LV_verse_HTML}' if oOET_LV_verse_HTML else ''}{f'\n{oOET_RV_verse_HTML}' if oOET_RV_verse_HTML else ''}'''
            # other_count += 1
            # if other_count >= 120:
            #     html = f'{html}\n<p class="summary">({len(thisWordNumberList)-other_count-1:,} more examples not listed)</p>'
            #     break
            displayCounter += 1
            if displayCounter >= maxWordsToShow: break
        if len(lemmaGlossesList) > numWordOETGlossesList:
            # print( f"{n}/{len(state.OETRefData['word_tables'][HebrewWordFileName])-1} {hebrewWord=} {wordGloss=} ({len(lemmaGlossesList)}) {lemmaGlossesList=} ({numWordOETGlossesList}) {wordOETGlossesList=}")
            assert lemmaGlossesList != ['']
            # NEVER_HAPPENS_BUT_PROBABLY_SHOULD_MAYBE -- Oh, it does happen at least once for 25401 hebrewWord='וְאֵלֶּה' wordGloss='and_these' (1) lemmaGlossesList=['and=these'] (0) wordOETGlossesList=[]
            wordsHtml = f'''{wordsHtml}\n<p class="lemmaGlossesSummary">The various word forms of the root word (lemma) ‘{lemmaLinksStr}’ {f"""have {len(lemmaGlossesList):,} different glosses: ‘<b>{"</b>’, ‘<b>".join(lemmaGlossesList)}</b>’""" if len(lemmaGlossesList)>1 else f"have only one gloss: ‘<b>{lemmaGlossesList[0]}</b>’"}.</p>'''
        elif len(thisWordNumberList) == 1:
            hebLemmaWordRowsList = state.OETRefData['OTLemmaRowNumbersDict'][noCantillations]
            # lemmaFormsList = state.OETRefData['OTLemmaFormsDict'][noCantillations]
            if len(hebLemmaWordRowsList) == 1:
                thisSingleLemmaRowNumber = hebLemmaWordRowsList[0]
                if len( state.OETRefData['OTWordRowNumbersDict'][thisSingleLemmaRowNumber] ) == 1:
                    # print( f"{ref} '{hebrew}' ({glossWords}) {lemma=} {hebLemmaWordRowsList=} {lemmaFormsList=} {morphemeGlossesList=}" )
                    # assert len(lemmaFormsList) == 1, f"{ref} {hebLemmaWordRowsList=} {lemmaFormsList=} {morphemeGlossesList=}"
                    # assert len(morphemeGlossesList) == 1
                    wordsHtml = f'''{wordsHtml.replace(lemmaLinksStr, f'{lemmaLinksStr}<sup>*</sup>', 1)}\n<p class="note"><sup>*</sup>Note: This is also the only occurrence of the word root <small>(lemma)</small> ‘{noCantillations}’ in the Hebrew originals.</p>'''

        extraHTMLList = []
        if mainGlossWord not in COMMON_ENGLISH_WORDS_LIST: # Ignore the most common words
            # List other words that are glossed similarly
            try:
                similarWords = (mainGlossWord,) + SIMILAR_GLOSS_WORDS_DICT[mainGlossWord]
                # print( f"      {mainGlossWord=} {similarWords=}")
            except KeyError: similarWords = (mainGlossWord,)
            extraWordSet, extraLemmaSet = set(), set()
            for similarWord in similarWords:
                # print( f"{similarWord=} from {similarWords=} {len(state.OETRefData['OETOTGlossWordDict'])=}")
                nList = state.OETRefData['OETOTGlossWordDict'][similarWord]
                # print( f"{similarWord=} from {similarWords=} {len(state.OETRefData['OETOTGlossWordDict'])=} {nList=}")
                # print( f'''    {n} {ref} {hebrewWord} '{mainGlossWord}' {f'{similarWord=} ' if similarWord!=mainGlossWord else ''}({len(nList)}) {nlist[:8]=}{'…' if len(nList)>8 else ''}''' )
                if len(nList) > 1:
                    if similarWord==mainGlossWord:
                        # assert n in nList, f"{n=} {mainGlossWord=} ({len(nList)}) {nList=}"
                        logging.warning( f"Not sure why {hh=} similarWord={mainGlossWord=} not in ({len(nList)})" )
                    # elif len(nList)>400:
                    else:
                        # print( f"This one {n=} similarWord={mainGlossWord=} was in ({len(nList)})" )
                        if len(nList)>400 and BibleOrgSysGlobals.verbosityLevel >= 4:
                            dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"preprocessHebrewWordsLemmasGlosses has EXCESSIVE {len(nList):,} entries for {mainGlossWord=} from {similarWord=}")
                    for thisN in nList:
                        # if thisN == hh: continue # That's the current word row
                        eWordRef, eRowType, eMorphemeRowList, eLemmaRowList, eStrongs, eMorphology, eWord, eNoCantillations, eMorphemeGlosses, eContextualMorphemeGlosses, eWordGloss, eContextualWordGloss, eGlossCapitalisation, eGlossPunctuation, eGlossOrder, eGlossInsert, eRole, eNesting, eTags = state.OETRefData['word_tables'][HebrewWordFileName][thisN].split( '\t' )
                        eHebrewWord = (eNoCantillations.replace( ',', '' ) # Remove morpheme breaks
                                        if eNoCantillations else eWord ) # Segs and notes have nothing in the noCantillations field
                        # eWordGloss = eWordGloss.replace( '=', '_' )
                        # eGloss = convert_Hebrew_word_gloss_spans( eContextualWordGloss if eContextualWordGloss else eWordGloss if eWordGloss else eContextualMorphemeGlosses if eContextualMorphemeGlosses else eMorphemeGlosses )
                        eLemmaLink = ''
                        if eHebrewWord!=hebrewWord or eMorphology!=morphology:
                            eBBB, eCVW = eWordRef.split( '_', 1 )
                            eC, eVW = eCVW.split( ':', 1 )
                            eV, eW = eVW.split( 'w', 1 )
                            eTidyBBB = getOETTidyBBB( eBBB )
                            eTidyBBBwithNotes = getOETTidyBBB( eBBB, addNotes=True )
                            eOSISbookCode = bos_books_codes_py.bos_to_osis_book_code( eBBB )

                            eLemmaLinksList, eLemmaLinksStr = [], ''
                            for eLemmaRowNumberStr in eLemmaRowList.split( ',' ):
                                # print( f"{lemmaRowNumberStr=}" )
                                try: eLemmaRowNumber = int(eLemmaRowNumberStr)
                                except ValueError: continue # could be empty string or '<<<MISSING>>>'
                                eLemmaHebrew = state.OETRefData['OTHebLemmaList'][eLemmaRowNumber]
                                if usedLemmasAccumulator is not None:
                                    usedLemmasAccumulator.append( eLemmaHebrew ) # Parent merges into state.OETRefData['usedHebLemmasSet'] (multiprocessing mode)
                                else:
                                    state.OETRefData['usedHebLemmasSet'].add( eLemmaHebrew ) # Used in next function to make lemma pages
                                eLemmaTrans = state.OETRefData['OTTransLemmaList'][eLemmaRowNumber]
                                eLemmaLink = f'<a title="View Hebrew lemma" href="../HebLem/{eLemmaTrans}.htm#Top">‘{eLemmaHebrew}’</a>'
                                eLemmaLinksList.append( eLemmaLink )
                            if eLemmaLinksList:
                                eLemmaLinksStr = f'''Lemmas=<b>{', '.join(eLemmaLinksList)}</b>''' if len(eLemmaLinksList)>1 else f'Lemma=<b>{eLemmaLinksList[0]}</b>'
                                extraLemmaSet.add( eLemmaLinksStr )

                            eHebrewPossibleLink = f'<a title="Go to word page" href="../HebWrd/{getHebrewWordpageFilename(thisN,state)}#Top">{eHebrewWord}</a>' if not state.TEST_MODE_FLAG or state.ALL_TEST_REFERENCE_PAGES_FLAG or eBBB in state.TEST_BOOK_LIST else eHebrewWord
                            extraWordSet.add( eHebrewPossibleLink )
                            eWordGloss = eWordGloss.replace( '=', '_' )
                            eGloss = convert_Hebrew_word_gloss_spans( eContextualWordGloss if eContextualWordGloss else eWordGloss if eWordGloss else eContextualMorphemeGlosses if eContextualMorphemeGlosses else eMorphemeGlosses )
                            eChosenGlossType = 'cWG' if eContextualWordGloss else 'wG' if eWordGloss else 'cMGs' if eContextualMorphemeGlosses else 'mGs'
                            assert '\\' not in eGloss, f"{hh=} {eGloss=}"
                            eTranslation = '<small>(no English gloss here)</small>' if not eGloss or eGloss=='-' \
                                                else f'''{GLOSS_TYPE_STRING_DICT[eChosenGlossType]}=‘<b>{eGloss}</b>’'''
                            for eExtraGlossType,eExtraGlossString in (('cWG',eContextualWordGloss),('wG',eWordGloss),('cMGs',eContextualMorphemeGlosses),('mGs',eMorphemeGlosses)):
                                if eExtraGlossType != eChosenGlossType and eExtraGlossString:
                                    eExtraGlossTypeString = 'possible word glosses' if eExtraGlossType=='wG' and '/' in eExtraGlossString \
                                                                            else GLOSS_TYPE_STRING_DICT[eExtraGlossType]
                                    eExtraGlossString = tidy_Hebrew_lemma_gloss( eExtraGlossString )
                                    eTranslation = f'''{eTranslation} {eExtraGlossTypeString}=‘<b>{eExtraGlossString}</b>’'''
                            eTranslation = eTranslation.replace(',',', ').replace('</','PRoTecT').replace('/', ' / ').replace('PRoTecT', '</') # looks much nicer
                            etidyMorphologyField = '' #= eMoodField = eTenseField = eVoiceField = ePersonField = eCaseField = eGenderField = eNumberField = ''
                            # if eMorphology:
                                # eTidyMorphologyFields = tidy_Hebrew_morphology( eRowType, eMorphology )
                                # eTidyMorphology = eMorphology[4:] if eMorphology.startswith('····') else eMorphology
                                # etidyMorphologyField = f'{eTidyMorphology}'
                                # if eTidyMorphology != '···': usedMorphologies.add( eTidyMorphology )
                            eOET_LV_verse_HTML = eOET_RV_verse_HTML = None
                            if not state.TEST_MODE_FLAG or eBBB in state.preloadedBibles['OET-RV']:
                                eOET_LV_verse_HTML, eOET_RV_verse_HTML = get_focused_OET_verse_HTML(
                                    level, eBBB, eC, eV, f'HebWrd/{getHebrewWordpageFilename(thisN,state)}' )
                            # print( f"     {eBBB} {eC}:{eV} {eOET_RV_verse_HTML=}")
                            extraHTMLList.append( f'''<p class="wordLine"><a title="View OET {eTidyBBB} text" href="{'../'*level}OET/byC/{eBBB}_C{eC}.htm#C{eC}V{eV}">{eTidyBBB} {eC}:{eV}</a>''' \
f''' <b>{eHebrewPossibleLink}</b> ({transliterate_Hebrew(eHebrewWord)}) <small>{etidyMorphologyField}</small>{f' {eLemmaLinksStr}' if eLemmaLinksStr else ''} {eTranslation}''' \
f''' <a title="Go to Open Scriptures Hebrew verse page" href="https://hb.OpenScriptures.org/structure/OshbVerse/index.html?b={eOSISbookCode}&c={eC}&v={eV}">OSHB {eTidyBBB} {eC}:{eV} word {eW}</a></p>{f'\n{eOET_LV_verse_HTML}' if eOET_LV_verse_HTML else ''}{f'\n{eOET_RV_verse_HTML}' if eOET_RV_verse_HTML else ''}'''
                        if not state.TEST_MODE_FLAG or eBBB in state.preloadedBibles['OET-RV'] else
                            f'''<p class="wordLine">{eTidyBBB} {eC}:{eV} ‘{eHebrewPossibleLink}’ <small>({etidyMorphologyField})</small>{f' Lemma={eLemmaLink}' if eLemmaLink else ''} ‘{eTranslation}’''' \
f''' <a title="Go to Open Scriptures Hebrew verse page" href="https://hb.OpenScriptures.org/structure/OshbVerse/index.html?b={eOSISbookCode}&c={eC}&v={eV}">OSHB {eTidyBBB} {eC}:{eV} word {eW}</a></p>{f'\n{eOET_LV_verse_HTML}' if eOET_LV_verse_HTML else ''}{f'\n{eOET_RV_verse_HTML}' if eOET_RV_verse_HTML else ''}''' )
        assert not wordsHtml.endswith('\n'), f"{wordsHtml=}"
        if extraHTMLList:
            wordsHtml = f'''{wordsHtml}\n<h2 class="otherHebrew">Hebrew words ({len(extraHTMLList):,}) other than {hebrewWord} <small>({tidyMorphologyFields})</small> with a gloss related to ‘{mainGlossWord}’</h2>'''
            if len(extraHTMLList) > 10:
                wordsHtml = f'''{wordsHtml}\n<p class="summary">Have {len(extraWordSet):,} other words{f" ({', '.join(extraWordSet)})" if len(extraWordSet)<30 else ''} with {len(extraLemmaSet):,} lemma{'' if len(extraLemmaSet)==1 else 's'} altogether ({', '.join(sorted(extraLemmaSet))})</p>'''
            wordsHtml = f'''{wordsHtml}\n{NEWLINE.join(extraHTMLList)}'''

    wordsHtml = ( wordsHtml.replace( ' <small>(<br> ', '\n<br><small> (' )# Tidy up formatting of similar word morphologies
                .replace( '\\untr ', '<span class="untr">').replace( '\\untr*', '</span>')
                .replace( '\\nd ', '<span class="nd">').replace( '\\nd*', '</span>')
                .replace( '\\add >', '<span class="addExtra">').replace( '\\add*', '</span>')
                .replace( '\\sup ', '<sup>').replace( '\\sup*', '</sup>')
                )
    assert '\\' not in wordsHtml, f"{wordsHtml=}"
    assert not wordsHtml.endswith('\n'), f"{wordsHtml=}"
    assert '</span>C1.htm' not in wordsHtml, f"{wordsHtml=}"

    keyHtml = ''
    if usedRoleLetters or usedMorphologies: # Add a key at the bottom
        for usedRoleLetter in sorted( usedRoleLetters ):
            keyHtml = f'{keyHtml} <b>{usedRoleLetter}</b>={CNTR_ROLE_NAME_DICT[usedRoleLetter]}'
        for usedMorphology in sorted( usedMorphologies ):
            try:
                keyHtml = f"{keyHtml} <b>{usedMorphology}</b>={CNTR_MORPHOLOGY_NAME_DICT[usedMorphology.upper()]}"
            except KeyError:
                logging.warning( f"create_Hebrew_word_pages: Missing {usedMorphology=}")
        if keyHtml:
            keyHtml = f'\n<p class="key" id="Key"><b>Key</b>:{keyHtml}</p>'

    # Now put it all together
    if rowType == 'seg' or 'note' in rowType:
        reference = f'{metadataBookName(BBB, None)} {C}:{V}'
        metadata = (f'{rowTypeField} in {reference} — source entry {hh}',
                    f'{rowTypeField} in the source text of {reference}, entry {hh} in the OET word table.')
    else:
        language = 'Aramaic' if rowType.startswith('A') else 'Hebrew'
        metadata = wordMetadata(language, BBB, C, V, W, hebrewWord, gloss)
    top = makeTop(level, None, 'word', None, state, metadata=metadata) \
            .replace( 'par/"', f'par/{BBB}/C{C}V{V}.htm#Top"' )
    wordsHtml = f'''{top}{add_reference_colour_key(wordsHtml, level, before=NEWLINE+'<p class="note" id="CompanionWebsiteNote">')}{keyHtml}{makeBottom( level, None, 'word' )}'''
    wordsHtml = mapHtmlLinks(wordsHtml, 'OET-LV', level, state, segmentType='reference')
    assert checkHtml( 'HebrewWordPage', wordsHtml )
    filepath = outputFolderPath.joinpath( word_output_filename )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as html_output_file:
        html_output_file.write( wordsHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"      Wrote {len(wordsHtml):,} characters to {word_output_filename}" )
    return True
# end of createOETReferencePages.create_Hebrew_word_page


def tidy_Hebrew_lemma_gloss( engGloss:str ) -> str:
    """
    """
    assert '<span class="ul">' not in engGloss # already
    adjGloss = openbibledata_rust.tidyHebrewLemmaGloss( engGloss )
    assert '\\' not in adjGloss and '>>' not in adjGloss, f"tidy_Hebrew_lemma_gloss( {engGloss=} ) -> {adjGloss=}"
    return adjGloss
# end of createOETReferencePages.tidy_Hebrew_lemma_gloss


def getFirstHebrewWordNumber( heb:str, morph:str ):
    return state.OETRefData['OTFormUsageDict'][(heb,morph)][0]
# end of createOETReferencePages.getFirstHebrewWordNumber


def _make_hebrew_lemma_HTML_segment( thisLemmaStr:str, thisLemmaRowsList, level:int, usedMorphologies:set ) -> str:
            """
            The guts of making a Hebrew lemma page (or a section of one for related words).

            Side-effects: adds entries to usedMorphologies
            """
            # for oN in thisLemmaRowsList:
            #     _oref, orowType, oMorphemeRowList, olemmaRowList, ostrongs, ocantillationHierarchy, omorphology, oword, _oNoCantillations, oMorphemeGlosses, oContextualMorphemeGlosses, oWordGloss, oContextualWordGloss, oglossCapitalisation, oglossPunctuation, oglossOrder, oglossInsert, oRole, oNesting, oTags = state.OETRefData['word_tables'][wordFileName][oN].split( '\t' )
            #     # usedRoleLetters.add( oRoleLetter )
            # # oRoleLetter remains set to the last value added to the set (which is the only value if len(oRoleSet)==1)

            if len(thisLemmaRowsList) > 150: # too many to list
                maxWordsToShow = 50
                lemmaHTML = f"<h2>Showing the first {maxWordsToShow} out of {len(thisLemmaRowsList):,} uses of Hebrew root <small>(lemma)</small> ‘{thisLemmaStr}’ ({transliterate_Hebrew(thisLemmaStr)}) in the Hebrew originals</h2>"
            else: # we can list all uses of the word
                maxWordsToShow = 150
                lemmaHTML = f"<h2>Have {len(thisLemmaRowsList):,} {'use' if len(thisLemmaRowsList)==1 else 'uses'} of Hebrew root <small>(lemma)</small> ‘{thisLemmaStr}’ ({transliterate_Hebrew(thisLemmaStr)}) in the Hebrew originals</h2>"
            for displayCounter,oN in enumerate( thisLemmaRowsList, start=1 ):
                oWordRef, oRowType, oMorphemeRowList, oLemmaRowList, oStrongs, oMorphology, oWord, oNoCantillations, oMorphemeGlosses, oContextualMorphemeGlosses, oWordGloss, oContextualWordGloss, oGlossCapitalisation, oGlossPunctuation, oGlossOrder, oGlossInsert, oRole, oNesting, oTags = state.OETRefData['word_tables'][HebrewWordFileName][oN].split( '\t' )
                # print( f"    {oWordRef=} {oOSHBid=} {orowType=} {len(thisLemmaRowsList)=}" )
                oHebrewWord = oNoCantillations
                oWordGloss = oWordGloss.replace( '=', '_' )
                oGloss = tidy_Hebrew_lemma_gloss( oContextualWordGloss if oContextualWordGloss else oWordGloss if oWordGloss else oContextualMorphemeGlosses if oContextualMorphemeGlosses else oMorphemeGlosses )
                chosenGlossType = 'cWG' if oContextualWordGloss else 'wG' if oWordGloss else 'cMGs' if oContextualMorphemeGlosses else 'mGs'
                # oFormattedContextGlossWords = oGloss # formatNTContextSpansOETGlossWords( oN, state )
                translation = f'''{GLOSS_TYPE_STRING_DICT[chosenGlossType]}=‘<b>{oGloss}</b>’''' if oGloss else '<small>(no English gloss here)</small>'
                for extraGlossType,extraGlossString in (('cWG',oContextualWordGloss),('wG',oWordGloss),('cMGs',oContextualMorphemeGlosses),('mGs',oMorphemeGlosses)):
                    if extraGlossType != chosenGlossType and extraGlossString:
                        extraGlossTypeString = 'possible glosses' if extraGlossType=='wG' and '/' in extraGlossString \
                                                                else GLOSS_TYPE_STRING_DICT[extraGlossType]
                        extraGlossString = tidy_Hebrew_lemma_gloss( extraGlossString )
                        translation = f'''{translation} {extraGlossTypeString}=‘<b>{extraGlossString}</b>’'''
                translation = translation.replace(',',', ').replace('</','PRoTecT').replace('/', ' / ').replace('PRoTecT', '</') # looks much nicer
                oBBB, oCVW = oWordRef.split( '_', 1 )
                oC, oVW = oCVW.split( ':', 1 )
                oV, oW = oVW.split( 'w', 1 ) if 'w' in oVW else (oVW, '')
                oOSISbookCode = bos_books_codes_py.bos_to_osis_book_code( oBBB )
                oTidyBBB = getOETTidyBBB( oBBB )
                oTidyBBBwithNotes = getOETTidyBBB( oBBB, addNotes=True )
                oOSISbookCode = bos_books_codes_py.bos_to_osis_book_code( oBBB )
                oTidyMorphology = oMorphology[4:] if oMorphology.startswith('····') else oMorphology
                if oTidyMorphology != '···': usedMorphologies.add( oTidyMorphology )
                oOET_LV_verse_HTML = oOET_RV_verse_HTML = None
                if not state.TEST_MODE_FLAG or oBBB in state.preloadedBibles['OET-RV']:
                    oOET_LV_verse_HTML, oOET_RV_verse_HTML = get_focused_OET_verse_HTML(
                        level, oBBB, oC, oV, f'HebWrd/{getHebrewWordpageFilename(oN,state)}' )
                # print( f"   {oBBB} {oC}:{oV} {oOET_RV_verse_HTML=}")
                oOETLink = f'''<a title="View OET {oTidyBBB} text" href="{'../'*level}OET/byC/{oBBB}_C{oC}.htm#C{oC}V{oV}">{oTidyBBBwithNotes} {oC}:{oV}</a>''' \
                                if not state.TEST_MODE_FLAG or oBBB in state.preloadedBibles['OET-RV'] \
                                    else f'{oTidyBBBwithNotes} {oC}:{oV}'
                oHebrewWordLink = f'<a title="Go to word page" href="../HebWrd/{getHebrewWordpageFilename(oN,state)}#Top">{oHebrewWord}</a>' if not state.TEST_MODE_FLAG or oBBB in state.preloadedBibles['OET-RV'] else oHebrewWord
                lemmaHTML = f'''{lemmaHTML}\n<p class="lemmaLine">{oOETLink} <b>{oHebrewWordLink}</b> ({transliterate_Hebrew(oHebrewWord.replace(',',', '))})''' \
                    f" {oTidyMorphology} {translation} " \
                    f'''<a title="Go to Open Scriptures Hebrew verse page" href="https://hb.OpenScriptures.org/structure/OshbVerse/index.html?b={oOSISbookCode}&c={oC}&v={oV}">OSHB {oTidyBBBwithNotes} {oC}:{oV} word {oW}</a></p>{f'\n{oOET_LV_verse_HTML}' if oOET_LV_verse_HTML else ''}{f'\n{oOET_RV_verse_HTML}' if oOET_RV_verse_HTML else ''}'''
                # other_count += 1
                # if other_count >= 120:
                #     lemmaHTML = f'{lemmaHTML}\n<p class="summary">({len(thisWordNumberList)-other_count-1:,} more examples not listed)</p>'
                #     break
                if displayCounter >= maxWordsToShow: break
            assert '\\' not in lemmaHTML, f"{lemmaHTML=}"
            assert not lemmaHTML.endswith('\n'), f"{lemmaHTML=}"
            lemmaHTML = mapHtmlLinks(lemmaHTML, 'OET-LV', level, state, segmentType='reference')
            assert checkHtml( 'HebrewLemmaSegment', lemmaHTML, segmentOnly=True )
            return lemmaHTML
    # end of createOETReferencePages._make_hebrew_lemma_HTML_segment


def create_Hebrew_lemma_page( level:int, lemmaIndex:int, hebLemma:str, prevLink:str, nextLink:str, outputFolderPath:Path, ll_output_filename:str ) -> bool:
        """
        Makes the one Hebrew lemma page (extracted from create_Hebrew_lemma_pages so that it can
            also be called by forked worker processes -- they inherit our module-level state).
        Assumes any TEST_MODE filtering has already been done by the caller.
        Returns True when the page has been written.
        """
        if BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 5: fnPrint( DEBUGGING_THIS_MODULE, f"create_Hebrew_lemma_page( {lemmaIndex} {hebLemma=} )" )
        lemmaList = list( state.OETRefData['OTLemmaGlossDict'] ) # was a local of create_Hebrew_lemma_pages before the multiprocessing extraction
        transliteratedLemma = transliterate_Hebrew( hebLemma )
        if transliteratedLemma == 'pitgām': # One is at ll=5803 hebLemma='פִּתְגָם' ll=5804 hebLemma='פִּתְגָּם'
            print( f"      Found pitgām at {lemmaIndex=} {hebLemma=} {transliteratedLemma=} wordRows={state.OETRefData['OTWordRowNumbersDict'][lemmaIndex]}" )
        vowellessLemma = removeHebrewVowelPointing( hebLemma )
        transliteratedVowellessLemma = transliterate_Hebrew( vowellessLemma )

        hebLemmaWordRowsList = state.OETRefData['OTWordRowNumbersDict'][lemmaIndex+1]
        language = hebrewTableLanguages(state.OETRefData['word_tables'][HebrewWordFileName], hebLemmaWordRowsList)
        # print( f"\n{lemmaIndex=} {len(lemmaList)=} {hebLemma=} {transliteratedLemma=} {state.OETRefData['OTWordRowNumbersDict'][lemmaIndex+1]=}\n{lemmaList[lemmaIndex]=}")
        # if hebLemma == 'בָּרָא': print( f"\ncreate_Hebrew_lemma_pages: lemma {lemmaIndex}: {hebLemma=} {vowellessLemma=} {transliteratedLemma=} {transliteratedVowellessLemma=} ({len(hebLemmaWordRowsList)}) {hebLemmaWordRowsList=}" ); assert False, "We want to stop here"
        hebLemmaFormsList = sorted( state.OETRefData['OTLemmaFormsDict'][hebLemma], key=lambda t2: -state.OETRefData['OTLemmaFormsCountDict'][(hebLemma,*t2)] )
        numHebLemmaOETGlossesList = len( state.OETRefData['OTLemmaGlossesDict'][hebLemma] )
        hebLemmaOETGlossesStrList = [f'‘<b>{lemmaGloss}</b>’({state.OETRefData["OTLemmaGlossesCountDict"][(hebLemma,lemmaGloss)]:,})'
                        for lemmaGloss in sorted( state.OETRefData['OTLemmaGlossesDict'][hebLemma], key=lambda lg: -state.OETRefData['OTLemmaGlossesCountDict'][(hebLemma,lg)] ) ]

        usedMorphologies = set()

        lemmasHtml = f'''<h1 id="Top">Hebrew root <small>(lemma)</small> ‘{hebLemma}’ ({transliteratedLemma})</h1>
{lexicalResourceLinks(level,'Heb',state,lemma=hebLemma)}<p class="pgNav">{prevLink}<b>{hebLemma}</b> <a title="Go to Hebrew word index" href="index.htm">⌂</a>{nextLink}</p>
<p class="btnBar"><button type="button" id="wordsButton" title="Hide/Show word lines" onclick="hide_show_words()">Hide words</button> <button type="button" id="versesButton" title="Hide/Show verse lines" onclick="hide_show_verses()">Hide verses</button></p>
<p class="summary">This root form (lemma) ‘{hebLemma}’ is used in {'only one form' if len(hebLemmaFormsList)==1 else f'{len(hebLemmaFormsList):,} different forms'} in the Hebrew originals: {', '.join([f'<a title="View Hebrew word form" href="../HebWrd/{getHebrewWordpageFilename(getFirstHebrewWordNumber(heb,morph), state)}#Top">{heb}</a> <small>({state.OETRefData["OTLemmaFormsCountDict"][(hebLemma,heb,morph)]:,}, {morph[4:] if morph.startswith("....") else morph})</small>' for heb,morph in hebLemmaFormsList])}.</p>
<p class="summary">In the <em>OET-LV</em>, it is glossed in {'only one way' if numHebLemmaOETGlossesList==1 else f'{numHebLemmaOETGlossesList:,} different ways'}: {tidy_Hebrew_lemma_gloss(', '.join(hebLemmaOETGlossesStrList))}.</p>'''

        lemmasHtml = f'''{lemmasHtml}\n{rvRenderingsSummaryHtml(sorted(set(hebLemmaWordRowsList)), state.OETRefData['OETRVRenderings'].get(HebrewWordFileName,{}))}'''

        lemmasHtml += lemmaOccurrenceSummary(level,'Heb',hebLemma,state)
        lemmasHtml = f"{lemmasHtml}\n{_make_hebrew_lemma_HTML_segment(hebLemma, hebLemmaWordRowsList, level, usedMorphologies)}{LEMMA_COLOUR_KEY_MARKER}" # Make all the Hebrew lemma pages

        # Consider related lemmas, e.g., with or without prefix
        this_extended_lemma_list = [hebLemma]
        for ll2, this_second_lemma in enumerate( lemmaList ):
            # print( f"  {mm} {this_second_lemma=}" )
            if this_second_lemma and len(this_second_lemma)>1 and this_second_lemma not in this_extended_lemma_list:
                prefix = None
                if this_second_lemma.endswith( hebLemma ):
                    prefix = this_second_lemma[:len(this_second_lemma)-len(hebLemma)]
                elif hebLemma.endswith( this_second_lemma ):
                    prefix = hebLemma[:len(hebLemma)-len(this_second_lemma)]
                if prefix and len(prefix) < 6:
                    if prefix in KNOWN_GREEK_PREFIXES:
                        # print(f"create_Hebrew_lemma_pages also got lemma '{this_second_lemma}' with prefix '{prefix}' (cf. '{lemma}')")
                        hebLemmaWordRowsList = state.OETRefData['OTLemmaRowNumbersDict'][this_second_lemma]
                        # lemmaFormsList = sorted( state.OETRefData['OTLemmaFormsDict'][this_second_lemma] )
                        # lemmaGlossesList = sorted( state.OETRefData['OTLemmaOETGlossesDict'][this_second_lemma] )
                        this_second_lemma_link = f'<a title="Go to lemma page" href="{lemmaFilename("Heb",this_second_lemma)}#Top">{this_second_lemma}</a>'
                        if len(this_extended_lemma_list) == 1:
                            lemmasHtml = f"{lemmasHtml}\n<h1>Other possible lexically-related lemmas</h1>"
                        lemmasHtml = f'''{lemmasHtml}
<h2>Hebrew root <small>(lemma)</small> ‘{this_second_lemma}’ <small>with prefix=‘{prefix}’</small></h2>
{_make_hebrew_lemma_HTML_segment(this_second_lemma_link, hebLemmaWordRowsList, level, usedMorphologies)}'''
                        this_extended_lemma_list.append( this_second_lemma )
                    # else:
                    #     print(f"create_Hebrew_lemma_pages ignored potential lemma '{this_second_lemma}' with unrecognised prefix '{prefix}' (cf. '{lemma}')")
        # if len(this_extended_lemma_list) > 1:
        #     print( f"Got {this_extended_lemma_list=}" )

        # Consider other lemmas with similar English glosses
        similarLemmaSet = set()
        lemmaOETGlossesList = state.OETRefData['OTLemmaGlossDict'][hebLemma]
        for lemmaGloss in lemmaOETGlossesList:
            # print( f"  A {lemmaGloss=}" )
            if lemmaGloss not in COMMON_ENGLISH_WORDS_LIST: # Ignore the most common words
                # List other lemmas that are glossed similarly
                try:
                    similarWords = (lemmaGloss,) + SIMILAR_GLOSS_WORDS_DICT[lemmaGloss]
                    # print( f"      {lemmaGloss=} {similarWords=} {ll} {lemma=} {lemmaGlossesList=}")
                except KeyError: similarWords = (lemmaGloss,)
                for similarWord in similarWords:
                    for otherLemma,otherLemmaGlosses in state.OETRefData['OTLemmaOETGlossesDict'].items():
                        # NOTE: otherLemmaGlosses contains raw words and well as HTML spans for gloss helpers, etc.
                        if otherLemma != hebLemma:
                            # print( f"{otherLemma=} {otherLemmaGlosses=}")
                            if similarWord in otherLemmaGlosses:
                                similarLemmaSet.add( otherLemma )
        if similarLemmaSet:
            # print( f"{lemma=} {lemmaGlossesList=} {extraLemmaSet=}" )
            lemmasHtml = f'''{lemmasHtml}
<h1>Lemmas with similar glosses to ‘{hebLemma}’ ({transliteratedLemma})</h1>'''
            for extraLemma in similarLemmaSet:
                transliteratedExtraLemma = transliterate_Hebrew( extraLemma )
                extra_lemma_link = f'<a title="Go to lemma page" href="{transliteratedExtraLemma}.htm#Top">{extraLemma}</a>'
                hebExtraLemmaWordRowsListA = state.OETRefData['OTLemmaRowNumbersDict'][extraLemma]
                assert len(hebExtraLemmaWordRowsListA) == 1
                try: rowNum = list(state.OETRefData['OTLemmaGlossDict']).index(extraLemma)
                except ValueError: continue # Lemma can be missing for some compound words, e.g., 'מִגְדַּל' migdel
                assert rowNum == hebExtraLemmaWordRowsListA[0] - 1
                hebExtraLemmaWordRowsListB = state.OETRefData['OTWordRowNumbersDict'][rowNum]
                # print( f"{extraLemma=} {transliteratedExtraLemma=} {rowNum=} ({len(hebExtraLemmaWordRowsListA)}) {hebExtraLemmaWordRowsListA=} ({len(hebExtraLemmaWordRowsListB)}) {hebExtraLemmaWordRowsListB}" )
                lemmasHtml = f"{lemmasHtml}\n{_make_hebrew_lemma_HTML_segment(extra_lemma_link, hebExtraLemmaWordRowsListB, level, usedMorphologies)}"
        assert not lemmasHtml.endswith('\n'), f"{lemmasHtml=}"

        # Consider other lemmas with contrastive English glosses
        contrastiveLemmaSet = set()
        for lemmaGloss in lemmaOETGlossesList:
            # print( f"  B {lemmaGloss=}" )
            if lemmaGloss not in COMMON_ENGLISH_WORDS_LIST: # Ignore the most common words
                # List other lemmas that are glossed as antonyms
                try:
                    contrastiveWords = CONTRASTIVE_GLOSS_WORDS_DICT[lemmaGloss]
                    print( f"      {lemmaGloss=} {contrastiveWords=} {lemmaIndex} {hebLemma=} {lemmaOETGlossesList=}")
                    NEVER_GETS_HERE
                except KeyError: contrastiveWords = []
                for contrastiveWord in contrastiveWords:
                    for otherLemma,otherLemmaGlosses in state.OETRefData['OTLemmaOETGlossesDict'].items():
                        # NOTE: otherLemmaGlosses contains raw words and well as HTML spans for gloss helpers, etc.
                        if otherLemma != hebLemma:
                            # print( f"Found {otherLemma=} {otherLemmaGlosses=}")
                            if contrastiveWord in otherLemmaGlosses:
                                assert otherLemma not in similarLemmaSet
                                contrastiveLemmaSet.add( otherLemma )
        if contrastiveLemmaSet:
            # print( f"{lemma=} {lemmaGlossesList=} {extraLemmaSet=}" )
            lemmasHtml = f'''{lemmasHtml}
<h1>Lemmas with contrastive glosses to ‘{hebLemma}’ ({transliteratedLemma})</h1>'''
            for contrastiveLemma in contrastiveLemmaSet:
                NEVER_GETS_HERE
                transliteratedContrastiveLemma = transliterate_Hebrew( contrastiveLemma )
                contrastive_lemma_link = f'<a title="Go to lemma page" href="{transliteratedContrastiveLemma}.htm#Top">{contrastiveLemma}</a>'
                hebContrastiveLemmaWordRowsListA = state.OETRefData['OTLemmaRowNumbersDict'][contrastiveLemma]
                assert len(hebContrastiveLemmaWordRowsListA) == 1
                rowNum = list(state.OETRefData['OTLemmaGlossDict']).index(contrastiveLemma)
                assert rowNum == hebContrastiveLemmaWordRowsListA[0] - 1
                hebContrastiveLemmaWordRowsListB = state.OETRefData['OTWordRowNumbersDict'][rowNum]
                print( f"{contrastiveLemma=} {transliteratedContrastiveLemma=} {rowNum=} ({len(hebContrastiveLemmaWordRowsListA)}) {hebContrastiveLemmaWordRowsListA=} ({len(hebContrastiveLemmaWordRowsListB)}) {hebContrastiveLemmaWordRowsListB}" )
                lemmasHtml = f"{lemmasHtml}\n{_make_hebrew_lemma_HTML_segment(contrastive_lemma_link, hebContrastiveLemmaWordRowsListB, level, usedMorphologies)}"
                # lemmasHtml = f"{lemmasHtml}\n{makeHebrewLemmaHTML(contrastive_lemma_link, state.OETRefData['OTLemmaRowNumbersDict'][contrastiveLemma])}"
        assert '\\' not in lemmasHtml, f"{lemmasHtml=}"
        assert not lemmasHtml.endswith('\n'), f"{lemmasHtml=}"

        # Consider other lemmas with the same root consonants
        lemmaSet = state.OETRefData['OTLemmasForRootDict'][vowellessLemma]
        # print( f"{hebLemma=} {vowellessLemma=} count={len(lemmaSet)} {lemmaSet=}")
        assert hebLemma in lemmaSet
        if len(lemmaSet) > 1:
            lemmasHtml = f'''{lemmasHtml}
<h1>Lemmas with same root consonants as ‘{vowellessLemma}’ ({transliteratedVowellessLemma})</h1>
<p class="rem">It's possible that {'some of these' if len(lemmaSet)>2 else 'this'} might not have any actual semantic connection to the main root above—use with caution.</p>'''
            for sameRootLemma in lemmaSet:
                if sameRootLemma == hebLemma: continue # This is already the page we're on
                transliteratedSameRootLemma = transliterate_Hebrew( sameRootLemma )
                # print( f"{sameRootLemma=} from {hebLemma=} {vowellessLemma=} count={len(lemmaSet)} {lemmaSet=}")
                other_lemma_link = f'<a title="Go to lemma page" href="{transliteratedSameRootLemma}.htm#Top">{sameRootLemma}</a>'
                # hebOtherLemmaWordRowsListA = state.OETRefData['OTLemmaRowNumbersDict'][sameRootLemma]
                # print( f"{vowellessLemma=} count={len(lemmaSet)} {sameRootLemma=} {transliteratedSameRootLemma=} ({len(hebOtherLemmaWordRowsListA)}) {hebOtherLemmaWordRowsListA=}" )
                # if hebOtherLemmaWordRowsListA: assert len(hebOtherLemmaWordRowsListA) == 1
                rowNum = list(state.OETRefData['OTLemmaGlossDict']).index(sameRootLemma) + 1
                # print( f"    {rowNum=}" )
                # if hebOtherLemmaWordRowsListA: assert rowNum == hebOtherLemmaWordRowsListA[0] - 1
                hebOtherLemmaWordRowsListB = state.OETRefData['OTWordRowNumbersDict'][rowNum]
                # print( f"    ({len(hebOtherLemmaWordRowsListB)}) {hebOtherLemmaWordRowsListB}" )
                lemmasHtml = f"{lemmasHtml}\n{_make_hebrew_lemma_HTML_segment(other_lemma_link, hebOtherLemmaWordRowsListB, level, usedMorphologies)}"
                # lemmasHtml = f"{lemmasHtml}\n{makeHebrewLemmaHTML(other_lemma_link, state.OETRefData['OTLemmaRowNumbersDict'][sameRootLemma])}"
        assert '\\' not in lemmasHtml, f"{lemmasHtml=}"
        assert not lemmasHtml.endswith('\n'), f"{lemmasHtml=}"

        if len(vowellessLemma) > 3:
            lemmaSet = set()
            if vowellessLemma[0] in 'מכ': # Then it's possibly a derived root with a prefix
                # print( f"  {hebLemma=} {vowellessLemma=} count={len(lemmaSet)} {lemmaSet=}")
                adjVowellessLemma = vowellessLemma[1:]
                lemmaSet.update( state.OETRefData['OTLemmasForRootDict'][adjVowellessLemma] )
                # print( f"         {adjVowellessLemma=} *NOW count={len(lemmaSet)} {lemmaSet=}")
            if vowellessLemma.endswith( 'אל' ): # Like 'שְׁמוּאֵל' Shemu'el
                # print( f"  EL {hebLemma=} {vowellessLemma=} count={len(lemmaSet)} {lemmaSet=}")
                adjVowellessLemma = vowellessLemma[:-2] # Remove the final consonant
                if len(adjVowellessLemma) > 3 and adjVowellessLemma[-1] in 'ו':
                    adjVowellessLemma = adjVowellessLemma[:-1] # Remove the preceding vowel
                # Change (the now) final consonants where required
                if   adjVowellessLemma[-1] == 'נ': adjVowellessLemma = f'{adjVowellessLemma[:-1]}ן'
                elif adjVowellessLemma[-1] == 'כ': adjVowellessLemma = f'{adjVowellessLemma[:-1]}ך'
                elif adjVowellessLemma[-1] == 'מ': adjVowellessLemma = f'{adjVowellessLemma[:-1]}ם'
                elif adjVowellessLemma[-1] == 'פ': adjVowellessLemma = f'{adjVowellessLemma[:-1]}ף'
                elif adjVowellessLemma[-1] == 'צ': adjVowellessLemma = f'{adjVowellessLemma[:-1]}ץ'
                lemmaSet.update( state.OETRefData['OTLemmasForRootDict'][adjVowellessLemma] )
                # print( f"  Adding {state.OETRefData['OTLemmasForRootDict'][adjVowellessLemma]} to lemma {ll_output_filename}" )
                # print( f"         {adjVowellessLemma=} NOW* count={len(lemmaSet)} {lemmaSet=}")
            elif vowellessLemma.endswith( 'יה' ): # Like '' Elijah
                # print( f"  YAH {hebLemma=} {vowellessLemma=} count={len(lemmaSet)} {lemmaSet=}")
                adjVowellessLemma = vowellessLemma[:-2] # Remove the final consonant
                if len(adjVowellessLemma) > 3 and adjVowellessLemma[-1] in 'ו':
                    adjVowellessLemma = adjVowellessLemma[:-1] # Remove the preceding vowel
                # Change (the now) final consonants where required
                if   adjVowellessLemma[-1] == 'נ': adjVowellessLemma = f'{adjVowellessLemma[:-1]}ן'
                elif adjVowellessLemma[-1] == 'כ': adjVowellessLemma = f'{adjVowellessLemma[:-1]}ך'
                elif adjVowellessLemma[-1] == 'מ': adjVowellessLemma = f'{adjVowellessLemma[:-1]}ם'
                elif adjVowellessLemma[-1] == 'פ': adjVowellessLemma = f'{adjVowellessLemma[:-1]}ף'
                elif adjVowellessLemma[-1] == 'צ': adjVowellessLemma = f'{adjVowellessLemma[:-1]}ץ'
                lemmaSet.update( state.OETRefData['OTLemmasForRootDict'][adjVowellessLemma] )
                # print( f"  Adding {state.OETRefData['OTLemmasForRootDict'][adjVowellessLemma]} to lemma {ll_output_filename}" )
                # print( f"         {adjVowellessLemma=} NOW* count={len(lemmaSet)} {lemmaSet=}")
            elif vowellessLemma[-1] in 'הן': # Then it's possibly a derived root with a suffix
                # print( f"  {hebLemma=} {vowellessLemma=} count={len(lemmaSet)} {lemmaSet=}")
                adjVowellessLemma = vowellessLemma[:-1] # Remove the final consonant
                if len(adjVowellessLemma) > 3 and adjVowellessLemma[-1] in 'ו':
                    adjVowellessLemma = adjVowellessLemma[:-1] # Remove the preceding vowel
                # Change (the now) final consonants where required
                if   adjVowellessLemma[-1] == 'נ': adjVowellessLemma = f'{adjVowellessLemma[:-1]}ן'
                elif adjVowellessLemma[-1] == 'כ': adjVowellessLemma = f'{adjVowellessLemma[:-1]}ך'
                elif adjVowellessLemma[-1] == 'מ': adjVowellessLemma = f'{adjVowellessLemma[:-1]}ם'
                elif adjVowellessLemma[-1] == 'פ': adjVowellessLemma = f'{adjVowellessLemma[:-1]}ף'
                elif adjVowellessLemma[-1] == 'צ': adjVowellessLemma = f'{adjVowellessLemma[:-1]}ץ'
                lemmaSet.update( state.OETRefData['OTLemmasForRootDict'][adjVowellessLemma] )
                # print( f"         {adjVowellessLemma=} NOW* count={len(lemmaSet)} {lemmaSet=}")
            vlWithoutY = vowellessLemma.replace( 'י', '' )
            if vlWithoutY != vowellessLemma and len(vlWithoutY)>=3:
                # print( f"Got {vlWithoutY=} from {vowellessLemma}" )
                # print( f"  Adding {state.OETRefData['OTLemmasForRootDict'][vlWithoutY]} to lemma {ll_output_filename}" )
                lemmaSet.update( state.OETRefData['OTLemmasForRootDict'][vlWithoutY] )
            vlWithoutV = vowellessLemma.replace( 'ו', '' )
            if vlWithoutV != vowellessLemma and len(vlWithoutV)>=3:
                # print( f"Got {vlWithoutV=} from {vowellessLemma}" )
                # print( f"  Adding {state.OETRefData['OTLemmasForRootDict'][vlWithoutV]} to lemma {ll_output_filename}" )
                lemmaSet.update( state.OETRefData['OTLemmasForRootDict'][vlWithoutV] )
            if 'י' in vowellessLemma and 'ו' in vowellessLemma:
                vlWithoutYV = vowellessLemma.replace( 'י', '' ).replace( 'ו', '' )
                if len(vlWithoutYV) >= 3:
                    # print( f"  Got {vlWithoutYV=} from {vowellessLemma}" )
                    # print( f"    Adding {state.OETRefData['OTLemmasForRootDict'][vlWithoutYV]} to lemma {ll_output_filename}" )
                    lemmaSet.update( state.OETRefData['OTLemmasForRootDict'][vlWithoutYV] )
            if lemmaSet:
                lemmasHtml = f'''{lemmasHtml}
    <h1>Lemmas with some of the same root consonants as ‘{vowellessLemma}’ ({transliteratedVowellessLemma})</h1>'''
                for similarRootLemma in sorted( lemmaSet ):
                    assert similarRootLemma != hebLemma
                    transliteratedSimilarRootLemma = transliterate_Hebrew( similarRootLemma )
                    # print( f"{similarRootLemma=} from {hebLemma=} {vowellessLemma=} count={len(lemmaSet)} {lemmaSet=}")
                    other_lemma_link = f'<a title="Go to lemma page" href="{transliteratedSimilarRootLemma}.htm#Top">{similarRootLemma}</a>'
                    # hebOtherLemmaWordRowsListA = state.OETRefData['OTLemmaRowNumbersDict'][similarRootLemma]
                    # print( f"{vowellessLemma=} count={len(lemmaSet)} {similarRootLemma=} {transliteratedSimilarRootLemma=} ({len(hebOtherLemmaWordRowsListA)}) {hebOtherLemmaWordRowsListA=}" )
                    # if hebOtherLemmaWordRowsListA: assert len(hebOtherLemmaWordRowsListA) == 1
                    rowNum = list(state.OETRefData['OTLemmaGlossDict']).index(similarRootLemma) + 1
                    # print( f"    {rowNum=}" )
                    # if hebOtherLemmaWordRowsListA: assert rowNum == hebOtherLemmaWordRowsListA[0] - 1
                    hebOtherLemmaWordRowsListB = state.OETRefData['OTWordRowNumbersDict'][rowNum]
                    # print( f"    ({len(hebOtherLemmaWordRowsListB)}) {hebOtherLemmaWordRowsListB}" )
                    lemmasHtml = f"{lemmasHtml}\n{_make_hebrew_lemma_HTML_segment(other_lemma_link, hebOtherLemmaWordRowsListB, level, usedMorphologies)}"
                    # lemmasHtml = f"{lemmasHtml}\n{makeHebrewLemmaHTML(other_lemma_link, state.OETRefData['OTLemmaRowNumbersDict'][similarRootLemma])}"
            assert '\\' not in lemmasHtml, f"{lemmasHtml=}"
            assert not lemmasHtml.endswith('\n'), f"{lemmasHtml=}"

        keyHtml = ''
        if usedMorphologies: # Add a key at the bottom
            for usedMorphology in sorted( usedMorphologies ):
                try:
                    keyHtml = f"{keyHtml} <b>{usedMorphology}</b>={CNTR_MORPHOLOGY_NAME_DICT[usedMorphology.upper()]}"
                except KeyError:
                    logging.warning( f"Missing {usedMorphology=}")
            if keyHtml:
                keyHtml = f'\n<p class="key" id="Key"><b>Key</b>:{keyHtml}</p>'

        # Now put it all together
        gloss = glossSummary(tidy_Hebrew_lemma_gloss(state.OETRefData['OTLemmaGlossDict'][hebLemma]))
        metadata = lemmaMetadata(language, hebLemma, transliteratedLemma, gloss)
        top = makeTop(level, None, 'lemma', None, state, metadata=metadata)
        lemmasHtml = f'''{top}{add_reference_colour_key(lemmasHtml, level, before=LEMMA_COLOUR_KEY_MARKER).replace(LEMMA_COLOUR_KEY_MARKER, '')}{keyHtml}{makeBottom( level, None, 'lemma' )}'''
        lemmasHtml = mapHtmlLinks(lemmasHtml, 'OET-LV', level, state, segmentType='reference')
        assert checkHtml( 'HebrewLemmaPage', lemmasHtml )
        filepath = outputFolderPath.joinpath( ll_output_filename )
        # assert not filepath.is_file(), f"{ll} {hebLemma=} {transliteratedLemma=} {filepath=}" # Check that we're not overwriting anything
        if filepath.is_file():
            logging.critical( f"create_Hebrew_lemma_pages was about to overwrite {filepath} for {lemmaIndex=} {hebLemma=} {transliteratedLemma=}" )
            filepath = outputFolderPath.joinpath( f'2{ll_output_filename}' )
            logging.critical( f"    Renamed to {filepath}" )
        with open( filepath, 'wt', encoding='utf-8' ) as html_output_file:
            html_output_file.write( lemmasHtml )
        return True
# end of createOETReferencePages.create_Hebrew_lemma_page


def _create_Hebrew_lemma_page_MP( parameters ):
    """
    Multiprocessing version! (forked children inherit our module-level state copy-on-write)

    Parameter is a 7-tuple containing the parameters (WITHOUT state -- use the inherited one).
    Returns True because changes that a child process makes to the inherited state are lost
        on exit (and this function doesn't need to accumulate anything for the parent).
    """
    # fnPrint( DEBUGGING_THIS_MODULE, f"_create_Hebrew_lemma_page_MP( {parameters} )" )
    # vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  _create_Hebrew_lemma_page_MP: Loading with {parameters}…" )
    result = create_Hebrew_lemma_page( *parameters )
    # vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"    Finishing _create_Hebrew_lemma_page_MP with {parameters} got {result=}." )
    return result
# end of createOETReferencePages._create_Hebrew_lemma_page_MP


def create_Hebrew_lemma_pages( level:int, outputFolderPath:Path, state:State ) -> None:
    """
    These end up in OBD/ref/HebLem/abc.htm

    TODO: Why does this take so long to run???
    TODO: Add related lemma info (not just prefixed ones, but adding synonyms, etc.)
    """
    if BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 5: fnPrint( DEBUGGING_THIS_MODULE, f"create_Hebrew_lemma_pages( {outputFolderPath}, {state.BibleVersions} )" )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  Checking/Making{'' if not state.TEST_MODE_FLAG or state.ALL_TEST_REFERENCE_PAGES_FLAG else ' up to'} {len(state.OETRefData['OTLemmaGlossDict']):,} Hebrew lemma pages…" )

    try: os.makedirs( outputFolderPath )
    except FileExistsError: pass # it was already there

    # Now make a page for each Hebrew lemma
    lemmaLinks:list[str] = [] # Used below to make an index page
    lemmaList = list( state.OETRefData['OTLemmaGlossDict'] )
    testFilterFlag = state.TEST_MODE_FLAG and not state.ALL_TEST_REFERENCE_PAGES_FLAG

    # Precompute the previous/next links for every lemma page. This produces exactly
    #  the same results as the old in-loop searches, just computed in one pass here
    #  so that the (possibly forked) page builders can be completely independent.
    prevUsedIndexes:list = [None] * len(lemmaList)
    nextUsedIndexes:list = [None] * len(lemmaList)
    if testFilterFlag: # Only the used lemmas get pages, so we search for the nearest ones
        usedHebLemmasSet = state.OETRefData['usedHebLemmasSet']
        lastUsedIndex = None
        for i,lemmaEntry in enumerate( lemmaList ):
            prevUsedIndexes[i] = lastUsedIndex
            if lemmaEntry in usedHebLemmasSet: lastUsedIndex = i
        nextUsedIndex = None
        for i in range( len(lemmaList)-1, -1, -1 ):
            nextUsedIndexes[i] = nextUsedIndex
            if lemmaList[i] in usedHebLemmasSet: nextUsedIndex = i
    else:
        for i in range( 1, len(lemmaList) ): prevUsedIndexes[i] = i - 1
        for i in range( len(lemmaList)-1 ): nextUsedIndexes[i] = i + 1

    # Build the task list (used by both the multiprocessing and sequential paths below)
    parameters, taskMetaList = [], []
    for lemmaIndex,hebLemma  in enumerate( lemmaList ):
        if testFilterFlag and hebLemma not in state.OETRefData['usedHebLemmasSet']:
            continue # Don't make this page
        transliteratedLemma = transliterate_Hebrew( hebLemma ) # needed for the filename hack below
        prevLI, nextLI = prevUsedIndexes[lemmaIndex], nextUsedIndexes[lemmaIndex]
        prevLink = f'<b><a title="Previous lemma" href="{lemmaFilename("Heb",lemmaList[prevLI])}#Top">←</a></b> ' if prevLI is not None else ''
        nextLink = f' <b><a title="Next lemma" href="{lemmaFilename("Heb",lemmaList[nextLI])}#Top">→</a></b>' if nextLI is not None else ''
        parameters.append( (level, lemmaIndex, hebLemma, prevLink, nextLink, outputFolderPath,
                            f"{'pitggām' if hebLemma=='פִּתְגָּם' else transliteratedLemma}.htm") )
        taskMetaList.append( (parameters[-1][6], hebLemma) )

    if BibleOrgSysGlobals.maxProcesses > 1 \
    and not BibleOrgSysGlobals.alreadyMultiprocessing: # Process all the lemma pages with different processes
        # NOTE: We use an explicit 'fork' context because Python 3.14 changed the default start method
        #        to 'forkserver' which would NOT inherit our huge module-level state (12 GiB of Bibles).
        #        Forked children share that memory copy-on-write, so this costs almost nothing extra.
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  Creating{'' if not state.TEST_MODE_FLAG or state.ALL_TEST_REFERENCE_PAGES_FLAG else ' up to'} {len(parameters):,} Hebrew lemma pages using {BibleOrgSysGlobals.maxProcesses} forked processes…" )
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, "    NOTE: Outputs (including error and warning messages) from various lemmas may be interspersed." )
        results = runParallelPages(_create_Hebrew_lemma_page_MP, parameters,
            taskNames=[str(p[1]) for p in parameters])
        assert len(results) == len(parameters)
    else: # no multi-processing
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"Creating {len(parameters):,} Hebrew lemma pages sequentially…" )
        results = []
        for n,oneParameterSet in enumerate( parameters, start=1 ):
            results.append( create_Hebrew_lemma_page( *oneParameterSet ) )
            if n % 500 == 0:
                if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
                    vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"      {n:,} made out of {len(parameters):,}…" )

    for n,(result,(ll_output_filename,hebLemma)) in enumerate( zip(results,taskMetaList), start=1 ):
        assert result, f"{n} {ll_output_filename} {hebLemma}"
        lemmaLinks.append(lemmaIndexLink(ll_output_filename,hebLemma,state.OETRefData['OTLemmaGlossDict'][hebLemma]))
        # if n % 2_000 == 0:
        #     vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"      {n:,} lemma page links collected out of {len(taskMetaList):,}…" )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f'''    Created {len(lemmaLinks):,}{f"/{len(state.OETRefData['OTLemmaGlossDict']):,}" if len(lemmaLinks) < len(state.OETRefData['OTLemmaGlossDict']) else ''} Hebrew lemma pages.''' )

    # Create index page for this folder
    filename = 'index.htm'
    filepath = outputFolderPath.joinpath( filename )
    metadata = lexicalIndexMetadata('Hebrew', 'lemma', len(lemmaLinks))
    top = makeTop(level, None, 'lemmaIndex', None, state, metadata=metadata)
    lemmaLinks.sort(key=lambda x: x.split('>')[1].split('<')[0])
    indexText = ' '.join( lemmaLinks )
    indexHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><a href="../HebWrd/index.htm#Top">Hebrew words index</a> <a href="../HebWrd/transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><span class="selectedBook">Hebrew lemmas index</span> <a href="transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><a href="../HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="../GrkWrd/index.htm#Top">Greek words index</a> <a href="../GrkWrd/transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><a href="../GrkLem/index.htm#Top">Greek lemmas index</a> <a href="../GrkLem/transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><a href="../GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="../Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <a href="../Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <a href="../Per/index.htm#Top">All people index</a> <a href="../Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="../Stats/index.htm#Top">Bible statistics</a></p>
<h1 id="Top">Hebrew Lemmas Index ({len(lemmaLinks):,})</h1>
{filterableIndex(level,'<p>'+indexText+'</p>',outputFolder=outputFolderPath,stem=filepath.stem,metadata=metadata,testMode=state.TEST_MODE_FLAG)}
{makeBottom( level, None, 'lemmaIndex' )}'''
    assert checkHtml( 'lemmaIndex', indexHtml )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )

    # Create transliterated index page for this folder
    filename = 'transIndex.htm'
    filepath = outputFolderPath.joinpath( filename )
    metadata = lexicalIndexMetadata('Hebrew', 'lemma', len(lemmaLinks), transliterated=True)
    top = makeTop(level, None, 'lemmaIndex', None, state, metadata=metadata)
    indexText = transliterateIndexLinks(indexText,transliterate_Hebrew)
    indexHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><a href="../HebWrd/index.htm#Top">Hebrew words index</a> <a href="../HebWrd/transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><a href="index.htm">Hebrew lemmas index</a> <span class="selectedBook">Transliterated Hebrew lemmas index</span></p>
<p class="note"><a href="../HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="../GrkWrd/index.htm#Top">Greek words index</a> <a href="../GrkWrd/transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><a href="../GrkLem/index.htm#Top">Greek lemmas index</a> <a href="../GrkLem/transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><a href="../GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="../Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <a href="../Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <a href="../Per/index.htm#Top">All people index</a> <a href="../Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="../Stats/index.htm#Top">Bible statistics</a></p>
<h1 id="Top">Transliterated Hebrew Lemmas Index ({len(lemmaLinks):,})</h1>
{filterableIndex(level,'<p>'+indexText+'</p>',outputFolder=outputFolderPath,stem=filepath.stem,metadata=metadata,testMode=state.TEST_MODE_FLAG)}
{makeBottom( level, None, 'lemmaIndex' )}'''
    assert checkHtml( 'lemmaIndex', indexHtml )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )

    del state.OETRefData['usedHebLemmasSet']
# end of createOETReferencePages.create_Hebrew_lemma_pages


GREEK_ROLE_TYPE_TABLE = { # Maps role names (from CNTR_ROLE_NAME_DICT) to UGG links
    'noun': '<a title="Go to grammar page" href="../UGG/noun.htm#Top">noun</a>',
    'substantive adjective': '<a title="Go to grammar page" href="../UGG/noun_substantive_adj.htm#Top">substantive adjective</a>',
    'adjective': '<a title="Go to grammar page" href="../UGG/adjective.htm#Top">adjective</a>',
    'determiner/case-marker': '<a title="Go to grammar page" href="../UGG/determiner.htm#Top">determiner/case-marker</a>',
    'pronoun': '<a title="Go to grammar page" href="../UGG/pronoun.htm#Top">pronoun</a>',
    'verb': '<a title="Go to grammar page" href="../UGG/verb.htm#Top">verb</a>',
    'interjection': '<a title="Go to grammar page" href="../UGG/interjection.htm#Top">interjection</a>',
    'preposition': '<a title="Go to grammar page" href="../UGG/preposition.htm#Top">preposition</a>',
    'adverb': '<a title="Go to grammar page" href="../UGG/adverb.htm#Top">adverb</a>',
    'conjunction': '<a title="Go to grammar page" href="../UGG/conjunction.htm#Top">conjunction</a>',
    'particle': '<a title="Go to grammar page" href="../UGG/particle.htm#Top">particle</a>',
    'proper noun': '<a title="Go to grammar page" href="../UGG/proper_noun.htm#Top">proper noun</a>',
}
GREEK_CASE_TYPE_TABLE = {
    'accusative': '<a title="Go to grammar page" href="../UGG/case_accusative.htm#Top">accusative</a>',
    'dative': '<a title="Go to grammar page" href="../UGG/case_dative.htm#Top">dative</a>',
    'genitive': '<a title="Go to grammar page" href="../UGG/case_genitive.htm#Top">genitive</a>',
    'nominative': '<a title="Go to grammar page" href="../UGG/case_nominative.htm#Top">nominative</a>',
    'vocative': '<a title="Go to grammar page" href="../UGG/case_vocative.htm#Top">vocative</a>',
}
GREEK_MOOD_TYPE_TABLE = { # Maps mood names (from CNTR_MOOD_NAME_DICT) to UGG links
    'indicative': '<a title="Go to grammar page" href="../UGG/mood_indicative.htm#Top">indicative</a>',
    'imperative': '<a title="Go to grammar page" href="../UGG/mood_imperative.htm#Top">imperative</a>',
    'subjunctive': '<a title="Go to grammar page" href="../UGG/mood_subjunctive.htm#Top">subjunctive</a>',
    'optative': '<a title="Go to grammar page" href="../UGG/mood_optative.htm#Top">optative</a>',
    'infinitive': '<a title="Go to grammar page" href="../UGG/mood_infinitive.htm#Top">infinitive</a>',
    'participle': '<a title="Go to grammar page" href="../UGG/mood_participle.htm#Top">participle</a>',
}
GREEK_TENSE_TYPE_TABLE = { # Maps tense names (from CNTR_TENSE_NAME_DICT) to UGG links
    'present': '<a title="Go to grammar page" href="../UGG/tense_present.htm#Top">present</a>',
    'imperfect': '<a title="Go to grammar page" href="../UGG/tense_imperfect.htm#Top">imperfect</a>',
    'future': '<a title="Go to grammar page" href="../UGG/tense_future.htm#Top">future</a>',
    'aorist': '<a title="Go to grammar page" href="../UGG/tense_aorist.htm#Top">aorist</a>',
    'perfect': '<a title="Go to grammar page" href="../UGG/tense_perfect.htm#Top">perfect</a>',
    'pluperfect': '<a title="Go to grammar page" href="../UGG/tense_pluperfect.htm#Top">pluperfect</a>',
}
GREEK_VOICE_TYPE_TABLE = { # Maps voice names (from CNTR_VOICE_NAME_DICT) to UGG links
    'active': '<a title="Go to grammar page" href="../UGG/voice_active.htm#Top">active</a>',
    'middle': '<a title="Go to grammar page" href="../UGG/voice_middle.htm#Top">middle</a>',
    'passive': '<a title="Go to grammar page" href="../UGG/voice_passive.htm#Top">passive</a>',
}
GREEK_PERSON_TYPE_TABLE = { # Maps person names (from CNTR_PERSON_NAME_DICT) to UGG links
    '1st': '<a title="Go to grammar page" href="../UGG/person_first.htm#Top">1st</a>',
    '2nd': '<a title="Go to grammar page" href="../UGG/person_second.htm#Top">2nd</a>',
    '3rd': '<a title="Go to grammar page" href="../UGG/person_third.htm#Top">3rd</a>',
}
GREEK_GENDER_TYPE_TABLE = { # Maps gender names (from CNTR_GENDER_NAME_DICT) to UGG links
    'masculine': '<a title="Go to grammar page" href="../UGG/gender_masculine.htm#Top">masculine</a>',
    'feminine': '<a title="Go to grammar page" href="../UGG/gender_feminine.htm#Top">feminine</a>',
    'neuter': '<a title="Go to grammar page" href="../UGG/gender_neuter.htm#Top">neuter</a>',
}
GREEK_NUMBER_TYPE_TABLE = { # Maps number names (from CNTR_NUMBER_NAME_DICT) to UGG links
    'singular': '<a title="Go to grammar page" href="../UGG/number_singular.htm#Top">singular</a>',
    'plural': '<a title="Go to grammar page" href="../UGG/number_plural.htm#Top">plural</a>',
}
GREEK_GRAMMAR_TABLES = (GREEK_ROLE_TYPE_TABLE, GREEK_MOOD_TYPE_TABLE, GREEK_TENSE_TYPE_TABLE,
                        GREEK_VOICE_TYPE_TABLE, GREEK_PERSON_TYPE_TABLE, GREEK_CASE_TYPE_TABLE,
                        GREEK_GENDER_TYPE_TABLE, GREEK_NUMBER_TYPE_TABLE)
def _link_greek_morphology_desc_to_grammar_pages( desc_str:str ) -> str:
    """
    Takes a comma-separated morphology description string (e.g.,
    'indicative,present,active,3rd person plural') and wraps each
    recognized grammar term in a link to the appropriate UGG page.
    """
    combined = {}
    for table in GREEK_GRAMMAR_TABLES:
        combined.update( table )
    result_parts = []
    for piece in desc_str.split( ',' ):
        piece = piece.strip()
        if piece in combined:
            result_parts.append( combined[piece] )
        else:
            words = piece.split()
            linked_words = []
            for word in words:
                linked_words.append( combined.get( word, word ) )
            result_parts.append( ' '.join( linked_words ) )
    return ',&hairsp;'.join( result_parts )
# end of createOETReferencePages._link_greek_morphology_desc_to_grammar_pages
def tidyGlossOfGreekWord( engGloss:str ) -> str:
        """
        The gloss might be the OET-LV gloss,
            or the original VLT gloss.
        """
            # .replace( '\\untr ', '<span class="untr">').replace( '\\untr*', '</span>') \
            # .replace( '\\nd ', '<span class="nd">').replace( '\\nd*', '</span>') \
            # .replace( '\\add ', '<span class="add">').replace( '\\add*', '</span>') \
        assert '.' not in engGloss
        assert '<span class="ul">' not in engGloss # already
        assert '\\add -' not in engGloss
        assert '\\add ¿' not in engGloss
        return openbibledata_rust.tidyGlossOfGreekWord( engGloss )
# end of createOETReferencePages.tidyGlossOfGreekWord


def tidy_Greek_lemma_gloss( engGloss:str ) -> str:
        """
        """
            # .replace( '\\untr ', '<span class="untr">').replace( '\\untr*', '</span>') \
            # .replace( '\\nd ', '<span class="nd">').replace( '\\nd*', '</span>') \
            # .replace( '\\add ', '<span class="add">').replace( '\\add*', '</span>') \
        assert '<span class="ul">' not in engGloss # already
        return openbibledata_rust.tidyGreekLemmaGloss( engGloss )
# end of createOETReferencePages.tidy_Greek_lemma_gloss


def getFirstGreekWordNumber( grk:str, roleLetter:str, morph:str ):
    return state.OETRefData['NTFormUsageDict'][(grk,roleLetter,morph)][0]
# end of createOETReferencePages.getFirstGreekWordNumber


def _make_greek_lemma_HTML_segment( thisLemmaStr:str, thisLemmaRowsList, level:int, usedRoleLetters:set, usedMorphologies:set ) -> str:
            """
            The guts of making a Greek lemma page (or a section of one for related words).

            Side-effects: adds entries to usedRoleLetters and usedMorphologies
            """
            oRoleSet = set()
            for oN in thisLemmaRowsList:
                _oWordRef, _oGreekWord, _oSRLemma, _oGrkLemma, _oVLTGlossWords, _oOETGlossWords, _oGlossCaps,_oProbability, _oExtendedStrongs, oRoleLetter, _oMorphology, _oTagsStr = state.OETRefData['word_tables'][GreekWordFileName][oN].split( '\t' )
                oRoleSet.add( oRoleLetter )
                # usedRoleLetters.add( oRoleLetter )
            # oRoleLetter remains set to the last value added to the set (which is the only value if len(oRoleSet)==1)

            if len(thisLemmaRowsList) > 150: # too many to list
                maxWordsToShow = 50
                lemmaHTML = f"<h2>Showing the first {maxWordsToShow} out of {len(thisLemmaRowsList):,} uses of Greek root word <small>(lemma)</small> ‘{thisLemmaStr}’ {f'<small>({CNTR_ROLE_NAME_DICT[oRoleLetter]})</small> ' if len(oRoleSet)==1 else ''}in the Greek originals</h2>"
            else: # we can list all uses of the word
                maxWordsToShow = 150
                lemmaHTML = f"<h2>Have {len(thisLemmaRowsList):,} {'use' if len(thisLemmaRowsList)==1 else 'uses'} of Greek root word <small>(lemma)</small> ‘{thisLemmaStr}’ {f'<small>({CNTR_ROLE_NAME_DICT[oRoleLetter]})</small> ' if len(oRoleSet)==1 else ''}in the Greek originals</h2>"
            for displayCounter,oN in enumerate( thisLemmaRowsList, start=1 ):
                oWordRef, oGreekWord, _oSRLemma, _oGrkLemma, oVLTGlossWords, oOETGlossWords, _oGlossCaps,_oProbability, _oExtendedStrongs, oRoleLetter, oMorphology, _oTagsStr = state.OETRefData['word_tables'][GreekWordFileName][oN].split( '\t' )
                oFormattedContextGlossWords = formatNTContextSpansOETGlossWords( oN, state )
                oBBB, oCVW = oWordRef.split( '_', 1 )
                oC, oVW = oCVW.split( ':', 1 )
                oV, oW = oVW.split( 'w', 1 )
                oTidyBBB = getOETTidyBBB( oBBB )
                oTidyBBBwithNotes = getOETTidyBBB( oBBB, addNotes=True )
                oTidyBbbb = getOETTidyBBB( oBBB, titleCase=True, allowFourChars=True )
                oTidyBbbbWithNotes = getOETTidyBBB( oBBB, titleCase=True, allowFourChars=True, addNotes=True )
                oTidyMorphology = oMorphology[4:] if oMorphology.startswith('····') else oMorphology
                usedRoleLetters.add( oRoleLetter )
                if oTidyMorphology != '···': usedMorphologies.add( oTidyMorphology )
                # if other_count == 0:
                oOETLink = f'''<a title="View OET {oTidyBBB} text" href="{'../'*level}OET/byC/{oBBB}_C{oC}.htm#C{oC}V{oV}">{oTidyBbbbWithNotes} {oC}:{oV}</a>''' \
                                if not state.TEST_MODE_FLAG or oBBB in state.preloadedBibles['OET-RV'] \
                                    else f'{oTidyBbbbWithNotes} {oC}:{oV}'
                oGreekWordLink = f'<a title="Go to word page" href="../GrkWrd/{getGreekWordpageFilename(oN, state )}#Top">{oGreekWord}</a>' if not state.TEST_MODE_FLAG or oBBB in state.preloadedBibles['OET-RV'] else oGreekWord
                translation = '<small>(no English gloss here)</small>' if oVLTGlossWords=='-' else f'''‘{tidy_Greek_lemma_gloss(oFormattedContextGlossWords)}’'''
                oOET_LV_verse_HTML = oOET_RV_verse_HTML = None
                if not state.TEST_MODE_FLAG or oBBB in state.preloadedBibles['OET-RV']:
                    oOET_LV_verse_HTML, oOET_RV_verse_HTML = get_focused_OET_verse_HTML(
                        level, oBBB, oC, oV, f'GrkWrd/{getGreekWordpageFilename(oN,state)}' )
                lemmaHTML = f'''{lemmaHTML}\n<p class="lemmaLine">{oOETLink} <b>{oGreekWordLink}</b> ({transliterate_Greek(oGreekWord)})''' \
                    f"{f' {CNTR_ROLE_NAME_DICT[oRoleLetter].title()}' if len(oRoleSet)>1 else ''} {oTidyMorphology}" \
                    f''' {translation} <a title="Go to Statistical Restoration Greek page" href="https://GreekCNTR.org/collation/?v={CNTR_BOOK_ID_MAP[oBBB]}{oC.zfill(3)}{oV.zfill(3)}">SR GNT {oTidyBbbb} {oC}:{oV} word {oW}</a></p>{f'\n{oOET_LV_verse_HTML}' if oOET_LV_verse_HTML else ''}{f'\n{oOET_RV_verse_HTML}' if oOET_RV_verse_HTML else ''}'''
                # other_count += 1
                # if other_count >= 120:
                #     lemmaHTML = f'{lemmaHTML}\n<p class="summary">({len(thisWordNumberList)-other_count-1:,} more examples not listed)</p>'
                #     break
                if displayCounter >= maxWordsToShow: break
            assert '\\' not in lemmaHTML, f"{lemmaHTML=}"
            return lemmaHTML
    # end of createOETReferencePages._make_greek_lemma_HTML_segment


def create_Greek_word_pages( level:int, outputFolderPath:Path, state:State ) -> None:
    """
    """
    if BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 5: fnPrint( DEBUGGING_THIS_MODULE, f"create_Greek_word_pages( {outputFolderPath}, {state.BibleVersions} )" )

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  Checking/Making {len(state.OETRefData['word_tables'][GreekWordFileName])-1:,} Greek word pages…" )

    try: os.makedirs( outputFolderPath )
    except FileExistsError: pass # it was already there


    # Now make a page for each Greek word (including the variants not used in the translation)
    numWordPagesMade = 0
    wordLinksForIndex:list[dict] = [] # Successful word pages, with searchable context
    state.OETRefData['usedGrkLemmas'], state.OETRefData['usedGrkStrongs'] = set(), set() # Used in next functions to make lemma and Strong's pages
    grkWordTable = state.OETRefData['word_tables'][GreekWordFileName]
    testFilterFlag = state.TEST_MODE_FLAG and not state.ALL_TEST_REFERENCE_PAGES_FLAG

    # Precompute the previous/next links for every word page. This produces exactly the same
    #  results as the old in-loop scans over the word table, just computed in one pass here
    #  so that the (possibly forked) page builders can be completely independent.
    prevUsedIndexes:list = [None] * len(grkWordTable)
    nextUsedIndexes:list = [None] * len(grkWordTable)
    if testFilterFlag: # Only the TEST_BOOK_LIST rows get pages, so we search for the nearest ones
        lastUsedIndex = None
        for i in range( 1, len(grkWordTable) ):
            prevUsedIndexes[i] = lastUsedIndex
            if grkWordTable[i].split( '\t', 1 )[0].split( '_', 1 )[0] in state.TEST_BOOK_LIST:
                lastUsedIndex = i
        nextUsedIndex = None
        for i in range( len(grkWordTable)-1, 0, -1 ):
            nextUsedIndexes[i] = nextUsedIndex
            if grkWordTable[i].split( '\t', 1 )[0].split( '_', 1 )[0] in state.TEST_BOOK_LIST:
                nextUsedIndex = i
    else:
        for i in range( 2, len(grkWordTable) ): prevUsedIndexes[i] = i - 1
        for i in range( 1, len(grkWordTable)-1 ): nextUsedIndexes[i] = i + 1

    # Build the task list (used by both the multiprocessing and sequential paths below)
    parameters, taskMetaList = [], []
    for gg, columns_string in enumerate( grkWordTable[1:], start=1 ):
        if not columns_string: continue # a blank line (esp. at end)
        ref, greekWord, _SRLemma, _GrkLemma, _VLTGlossWordsStr, _OETGlossWordsStr, _glossCaps, _probability, _extendedStrongs, _roleLetter, _morphology, _tagsStr = columns_string.split( '\t' )
        BBB, _CVW = ref.split( '_', 1 )
        if testFilterFlag and BBB not in state.TEST_BOOK_LIST:
            continue # In some test modes, we only make the relevant word pages
        output_filename = getGreekWordpageFilename( gg, state )
        if DEBUGGING_THIS_MODULE or BibleOrgSysGlobals.debugFlag: # NOTE: this makes the function quite a bit slower
            # Check that we're not creating any duplicate filenames (that will then be overwritten)
            assert output_filename not in used_word_filenames, f"Greek {gg} {output_filename}"
            used_word_filenames.append( output_filename )
        prevLI, nextLI = prevUsedIndexes[gg], nextUsedIndexes[gg]
        prevLink = f'<b><a title="Previous word" href="{getGreekWordpageFilename(prevLI, state )}#Top">←</a></b> ' if prevLI is not None else ''
        nextLink = f' <b><a title="Next word" href="{getGreekWordpageFilename(nextLI, state )}#Top">→</a></b>' if nextLI else ''
        parameters.append( (level, gg, columns_string, prevLink, nextLink, outputFolderPath, output_filename) )
        taskMetaList.append( (output_filename, greekWord) )

    if BibleOrgSysGlobals.maxProcesses > 1 \
    and not BibleOrgSysGlobals.alreadyMultiprocessing: # Process all the word pages with different processes
        # NOTE: We use an explicit 'fork' context because Python 3.14 changed the default start method
        #        to 'forkserver' which would NOT inherit our huge module-level state (12 GiB of Bibles).
        #        Forked children share that memory copy-on-write, so this costs almost nothing extra.
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  Creating {len(parameters):,} Greek word pages using {BibleOrgSysGlobals.maxProcesses} forked processes…" )
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, "    NOTE: Outputs (including error and warning messages) from various words may be interspersed." )
        results = runParallelPages(_create_Greek_word_page_MP, parameters,
            taskNames=[str(p[1]) for p in parameters])
        assert len(results) == len(parameters)
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    Collecting{'' if not state.TEST_MODE_FLAG or state.ALL_TEST_REFERENCE_PAGES_FLAG else ' up to'} {len(parameters):,} Greek word page results…" )
        for n,((result, usedStrongsNumbers, usedLemmas),(output_filename,greekWord),parametersForWord) in enumerate( zip(results,taskMetaList,parameters), start=1 ):
            assert result, f"{n} {output_filename} {greekWord}"
            state.OETRefData['usedGrkStrongs'].update( usedStrongsNumbers ) # Used in next function to make Strong's pages
            state.OETRefData['usedGrkLemmas'].update( usedLemmas ) # Used in next function to make lemma pages
            wordLinksForIndex.append(wordIndexRecord('Grk',output_filename,greekWord,parametersForWord[2].split('\t')))
            numWordPagesMade += 1
    else: # no multi-processing
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"Creating {len(parameters):,} Greek word pages sequentially…" )
        for n,oneParameterSet in enumerate( parameters, start=1 ):
            output_filename, greekWord = taskMetaList[n-1]
            if create_Greek_word_page( *oneParameterSet, state ):
                wordLinksForIndex.append(wordIndexRecord('Grk',output_filename,greekWord,oneParameterSet[2].split('\t')))
                numWordPagesMade += 1
            if n % 40_000 == 0:
                if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
                    vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"      {numWordPagesMade:,} made out of {len(parameters):,}…" )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f'''      Created {numWordPagesMade:,}{f"/{len(state.OETRefData['word_tables'][GreekWordFileName])-1:,}" if numWordPagesMade < len(state.OETRefData['word_tables'][GreekWordFileName])-1 else ''} Greek word pages (using {len(state.OETRefData['usedGrkLemmas']):,} Greek lemmas).''' )

    # Create index page for this folder
    filename = 'index.htm'
    filepath = outputFolderPath.joinpath( filename )
    wordLinksForIndex.extend(row for row in dcWordIndexRecords(state,'../DCWrd/') if row['language']=='Greek')
    wordGroups = groupWordIndex(wordLinksForIndex,transliterate_Greek)
    metadata = lexicalIndexMetadata('Greek', 'word', len(wordGroups))
    top = makeTop(level, None, 'wordIndex', None, state, metadata=metadata)
    indexHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><a href="../HebWrd/index.htm#Top">Hebrew words index</a> <a href="../HebWrd/transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><a href="../HebLem/index.htm#Top">Hebrew lemmas index</a> <a href="../HebLem/transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><a href="../HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><span class="selectedBook">Greek words index</span> <a href="transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><a href="../GrkLem/index.htm#Top">Greek lemmas index</a> <a href="../GrkLem/transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><a href="../GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="../Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <a href="../Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <a href="../Per/index.htm#Top">All people index</a> <a href="../Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="../Stats/index.htm#Top">Bible statistics</a></p>
<h1 id="Top">Greek Words Index ({len(wordGroups):,} spellings; {len(wordLinksForIndex):,} occurrences)</h1>
{wordIndex(level,wordGroups,outputFolderPath,metadata=metadata,testMode=state.TEST_MODE_FLAG)}
{makeBottom( level, None, 'wordIndex' )}'''
    assert checkHtml( 'wordIndex', indexHtml )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )

    # Create a transliterated index page for this folder
    filename = 'transIndex.htm'
    filepath = outputFolderPath.joinpath( filename )
    metadata = lexicalIndexMetadata('Greek', 'word', len(wordGroups), transliterated=True)
    top = makeTop(level, None, 'wordIndex', None, state, metadata=metadata)
    indexHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><a href="../HebWrd/index.htm#Top">Hebrew words index</a> <a href="../HebWrd/transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><a href="../HebLem/index.htm#Top">Hebrew lemmas index</a> <a href="../HebLem/transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><a href="../HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="index.htm">Greek words index</a> <span class="selectedBook">Transliterated Greek words index</span></p>
<p class="note"><a href="../GrkLem/index.htm#Top">Greek lemmas index</a> <a href="../GrkLem/transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><a href="../GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="../Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <a href="../Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <a href="../Per/index.htm#Top">All people index</a> <a href="../Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="../Stats/index.htm#Top">Bible statistics</a></p>
<h1 id="Top">Transliterated Greek Words Index ({len(wordGroups):,} spellings; {len(wordLinksForIndex):,} occurrences)</h1>
{wordIndex(level,wordGroups,outputFolderPath,transliterated=True,metadata=metadata,testMode=state.TEST_MODE_FLAG)}
{makeBottom( level, None, 'wordIndex' )}'''
    assert checkHtml( 'wordIndex', indexHtml )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )
# end of createOETReferencePages.create_Greek_word_pages


def create_Greek_word_page( level:int, gg:int, columns_string:str, prevLink:str, nextLink:str, outputFolderPath:Path, output_filename:str, state:State,
                            usedStrongsAccumulator:list[int]|None=None, usedLemmasAccumulator:list[str]|None=None ) -> bool:
        """
        Makes the one Greek word page (extracted from create_Greek_word_pages so that it can also be
            called by forked worker processes -- they inherit our module-level state copy-on-write).
        If the two accumulators are supplied (multiprocessing mode), used Strong's numbers / Greek lemmas
            are appended to them (and merged into state by the parent process)
            instead of being added directly to the state sets (which child changes would be lost).
        Assumes any TEST_MODE filtering has already been done by the caller.
        Returns True when the page has been written.
        """
        if BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 5: fnPrint( DEBUGGING_THIS_MODULE, f"create_Greek_word_page( {level}, {gg}, ..., {output_filename} ... )" )
        usedRoleLetters, usedMorphologies = set(), set()

        ref, greekWord, SRLemma, GrkLemma, VLTGlossWordsStr, OETGlossWordsStr, glossCaps, probability, extendedStrongs, roleLetter, morphology, tagsStr = columns_string.split( '\t' )

        BBB, CVW = ref.split( '_', 1 )
        assert not state.TEST_MODE_FLAG or state.ALL_TEST_REFERENCE_PAGES_FLAG or BBB in state.TEST_BOOK_LIST
        C, VW = CVW.split( ':', 1 )
        V, W = VW.split( 'w', 1 )
        # ourTidyBBB = getOETTidyBBB( BBB, addNotes=True )
        ourTidyBbb = getOETTidyBBB( BBB, titleCase=True )
        ourTidyBbbWithNotes = getOETTidyBBB( BBB, titleCase=True, addNotes=True )
        tidyBbbb = getOETTidyBBB( BBB, titleCase=True, allowFourChars=True )

        # dPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  Got '{columns_string}' for '{output_filename}'" )
        formattedOETGlossWords = formatNTSpansGlossWords( OETGlossWordsStr )
        formattedVLTGlossWords = formatNTSpansGlossWords( VLTGlossWordsStr )
        formattedContextGlossWords = formatNTContextSpansOETGlossWords( gg, state )
        mainGlossWord = None
        for someGlossWord in OETGlossWordsStr \
                                .replace('\\add ','').replace('\\add*','') \
                                .replace('\\sup ','').replace('\\sup*','') \
                                .split( ' ' ):
            # print( f"{someGlossWord=}" )
            if '˱' not in someGlossWord and '˓' not in someGlossWord and '‹' not in someGlossWord: # We only want the main words not gloss helpers, etc.
                assert not mainGlossWord, f"There should only be ONE {BBB} {C}:{V}w{W} {mainGlossWord=} {someGlossWord=} from {gg} {columns_string=}"
                mainGlossWord = someGlossWord.split('/(')[0] # Throw away any Hebrew names #.replace('\\add_','\\add ')
        if mainGlossWord and ('\\' in mainGlossWord or '/' in mainGlossWord):
            if '\\' in mainGlossWord: print( f"{gg=} {mainGlossWord=} from {OETGlossWordsStr=}"); assert False, "We want to stop here"
        if extendedStrongs == 'None': extendedStrongs = None
        if roleLetter == 'None': roleLetter = None
        if morphology == 'None': morphology = None

        strongs = extendedStrongs[:-1] if extendedStrongs else None # drop the last digit
        if strongs:
            if usedStrongsAccumulator is not None:
                usedStrongsAccumulator.append( getPositiveLeadingInt(strongs) ) # Parent merges into state.OETRefData['usedGrkStrongs'] (multiprocessing mode)
            else:
                state.OETRefData['usedGrkStrongs'].add( getPositiveLeadingInt(strongs) ) # Used in next function to make Strong's pages

        roleField = ''
        if roleLetter:
            roleName = CNTR_ROLE_NAME_DICT[roleLetter]
            if roleName=='noun' and 'U' in glossCaps:
                roleName = 'proper noun'
            try: roleNameField = GREEK_ROLE_TYPE_TABLE[roleName]
            except KeyError: roleNameField = roleName
            roleField = f' Word role=<b>{roleNameField}</b>'
            usedRoleLetters.add( roleLetter )

        nominaSacraField = 'Marked with <span class="nominaSacra">Nomina Sacra</span>' if 'N' in glossCaps else ''

        # probabilityField = f'<small>(P={probability}%)</small> ' if probability else ''

        # morphologyField =
        tidyRoleMorphology = tidyMorphology = moodField = tenseField = voiceField = personField = caseField = genderField = numberField = ''
        if morphology:
            # morphologyField = f' Morphology=<b>{morphology}</b>:' # Not currently used since we give all the following information instead
            tidyMorphology = morphology[4:] if morphology.startswith('····') else morphology
            tidyRoleMorphology = f'{roleLetter}-{tidyMorphology}'
            assert len(morphology) == 7, f"Got {ref} '{greekWord}' morphology ({len(morphology)}) = '{morphology}'"
            mood,tense,voice,person,case,gender,number = morphology
            if mood!='·':
                moodName = CNTR_MOOD_NAME_DICT[mood]
                try: moodNameField = GREEK_MOOD_TYPE_TABLE[moodName] # returns a link to the UGG
                except KeyError: moodNameField = moodName
                moodField = f'  mood=<b>{moodNameField}</b>'
            if tense!='·':
                tenseName = CNTR_TENSE_NAME_DICT[tense]
                try: tenseNameField = GREEK_TENSE_TYPE_TABLE[tenseName] # returns a link to the UGG
                except KeyError: tenseNameField = tenseName
                tenseField = f'  tense=<b>{tenseNameField}</b>'
            if voice!='·':
                voiceName = CNTR_VOICE_NAME_DICT[voice]
                try: voiceNameField = GREEK_VOICE_TYPE_TABLE[voiceName] # returns a link to the UGG
                except KeyError: voiceNameField = voiceName
                voiceField = f'  voice=<b>{voiceNameField}</b>'
            if person!='·':
                personName = CNTR_PERSON_NAME_DICT[person]
                try: personNameField = GREEK_PERSON_TYPE_TABLE[personName] # returns a link to the UGG
                except KeyError: personNameField = personName
                personField = f'  person=<b>{personNameField}</b>'
            if case!='·':
                caseName = CNTR_CASE_NAME_DICT[case]
                try: caseNameField = GREEK_CASE_TYPE_TABLE[caseName] # returns a link to the UGG
                except KeyError: caseNameField = caseName
                caseField = f'  case=<b>{caseNameField}</b>'
            if gender!='·':
                genderName = CNTR_GENDER_NAME_DICT[gender]
                try: genderNameField = GREEK_GENDER_TYPE_TABLE[genderName] # returns a link to the UGG
                except KeyError: genderNameField = genderName
                genderField = f'  gender=<b>{genderNameField}</b>'
            if number!='·':
                numberName = CNTR_NUMBER_NAME_DICT[number]
                try: numberNameField = GREEK_NUMBER_TYPE_TABLE[numberName] # returns a link to the UGG
                except KeyError: numberNameField = numberName
                numberField = f'  number=<b>{numberNameField}</b>'
            if tidyMorphology != '···': usedMorphologies.add( tidyMorphology )
        else:
            tidyRoleMorphology = roleLetter
        translation = '<small>(no English gloss here)</small>' if not OETGlossWordsStr or OETGlossWordsStr=='-' else f'''‘{tidyGlossOfGreekWord(formattedContextGlossWords)}’'''
        capsField = f' <small>(Caps={glossCaps})</small>' if glossCaps else ''

        # Add pointers to people, locations, etc.
        semanticExtras = nominaSacraField
        if tagsStr:
            for semanticTag in tagsStr.split( ';' ):
                tagPrefix, tag = semanticTag[0], semanticTag[1:]
                # print( f"{BBB} {C}:{V} '{semanticTag}' from {tagsStr=}" )
                if tagPrefix == 'P':
                    semanticExtras = f'''{semanticExtras}{' ' if semanticExtras else ''}Person=<a title="View person details" href="../Per/{tag}.htm#Top">{tag}</a>'''
                elif tagPrefix == 'L':
                    semanticExtras = f'''{semanticExtras}{' ' if semanticExtras else ''}Location=<a title="View place details" href="../Loc/{tag}.htm#Top">{tag}</a>'''
                elif tagPrefix == 'Y':
                    year = tag
                    semanticExtras = f'''{semanticExtras}{' ' if semanticExtras else ''}Year={year}{' AD' if int(year)>0 else ''}'''
                elif tagPrefix == 'T':
                    semanticExtras = f'''{semanticExtras}{' ' if semanticExtras else ''}TimeSeries={tag}'''
                elif tagPrefix == 'E':
                    semanticExtras = f'''{semanticExtras}{' ' if semanticExtras else ''}Event={tag}'''
                elif tagPrefix == 'G':
                    semanticExtras = f'''{semanticExtras}{' ' if semanticExtras else ''}Group={tag}'''
                elif tagPrefix == 'F':
                    semanticExtras = f'''{semanticExtras}{' ' if semanticExtras else ''}Referred to from <a title="Go to referent word" href="{getGreekWordpageFilename(int(tag), state)}#Top">Word #{tag}</a>'''
                elif tagPrefix == 'R':
                    semanticExtras = f'''{semanticExtras}{' ' if semanticExtras else ''}Refers to <a title="Go to referred word" href="{getGreekWordpageFilename(int(tag), state)}#Top">Word #{tag}</a>'''
                else:
                    logging.critical( f"Unknown '{tagPrefix}' word tag in {gg}: {columns_string}")
                    unknownTag
        if usedLemmasAccumulator is not None:
            usedLemmasAccumulator.append( GrkLemma ) # Parent merges into state.OETRefData['usedGrkLemmas'] (multiprocessing mode)
        else:
            state.OETRefData['usedGrkLemmas'].add( GrkLemma ) # Used in next function to make lemma pages
        lemmaLink = f'<a title="View Greek root word" href="../GrkLem/{SRLemma}.htm#Top">{SRLemma}</a>'
        lemmaGlossesList = sorted( state.OETRefData['NTLemmaOETGlossesDict'][SRLemma] )
        numWordOETGlossesList = len( state.OETRefData['NTFormOETGlossesDict'][(greekWord,roleLetter,morphology)] )
        wordOETGlossesList = sorted( state.OETRefData['NTFormOETGlossesDict'][(greekWord,roleLetter,morphology)] ) # Only used for comparison later with wordVLTGlossesList
        wordOETGlossesStrList = [f'‘<b>{wordGloss}</b>’({state.OETRefData['NTFormOETGlossesCountDict'][(greekWord,roleLetter,morphology,wordGloss)]:,})'
                        for wordGloss in sorted( state.OETRefData['NTFormOETGlossesDict'][(greekWord,roleLetter,morphology)], key=lambda wg: -state.OETRefData['NTFormOETGlossesCountDict'][(greekWord,roleLetter,morphology,wg)] ) ]
        wordVLTGlossesList = sorted( state.OETRefData['NTFormVLTGlossesDict'][(greekWord,roleLetter,morphology)] )


        oetLink = f''' <a title="Read passage in OET" href="{'../'*level}OET/byC/{BBB}_C{C}.htm#C{C}V{V}">{ourTidyBbbWithNotes}{NARROW_NON_BREAK_SPACE}{C}</a>'''
        parallelLink = f''' <b><a title="View verse in many parallel versions" href="{'../'*level}par/{BBB}/C{C}V{V}.htm#Top">║</a></b>'''
        interlinearLink = f''' <b><a title="View interlinear verse word-by-word" href="{'../'*level}ilr/{BBB}/C{C}V{V}.htm#Top">═</a></b>''' if BBB in state.booksToLoad['OET'] else ''
#  Strong's=<a title="Goes to Strong's dictionary" href="https://BibleHub.com/greek/{strongs}.htm">{extendedStrongs}</a> Lemma=<b>{lemmaLink}</b>
        focusedVerses = ''
        if probability and (not state.TEST_MODE_FLAG or BBB in state.preloadedBibles['OET-RV']):
            focusedVerses = '\n'.join(get_focused_OET_verse_HTML(
                level, BBB, C, V, f'GrkWrd/{getGreekWordpageFilename(gg,state)}'))
        wordsHtml = f'''{'' if probability else '<div class="unusedWord">'}<h2>Open English Translation (OET)</h2>\n<h1 id="Top">Koine Greek wordlink #{gg}{'' if probability else ' <small>(Unused Greek word variant)</small>'}</h1>
<p class="pgNav">{prevLink}{f'<b>{greekWord}</b>' if greekWord else '<small>(blank)</small>'} <a title="Go to Greek word index" href="index.htm">⌂</a>{nextLink}{oetLink}{parallelLink}{interlinearLink}</p>
<p class="btnBar"><button type="button" id="wordsButton" title="Hide/Show word lines" onclick="hide_show_words()">Hide words</button> <button type="button" id="versesButton" title="Hide/Show verse lines" onclick="hide_show_verses()">Hide verses</button></p>
<p class="link"><a title="Go to Statistical Restoration Greek page" href="https://GreekCNTR.org/collation/?v={CNTR_BOOK_ID_MAP[BBB]}{C.zfill(3)}{V.zfill(3)}">SR GNT {tidyBbbb} {C}:{V}</a>
 {f'<b>{greekWord}</b>' if greekWord else '<small>(blank)</small>'} ({transliterate_Greek(greekWord)}) {translation}{capsField if state.TEST_MODE_FLAG else ''}
 Strong\'s={f'<a title="Goes to Strong\'s dictionary" href="{'../'*level}ref/GrkStrng/G{strongs}.htm#Top">{extendedStrongs}</a>' if extendedStrongs else '<small>(none)</small>'} Lemma=<b>{lemmaLink}</b>
<br> {roleField}{moodField}{tenseField}{voiceField}{personField}{caseField}{genderField}{numberField}{f'{NEWLINE}<br>  {semanticExtras}' if semanticExtras else ''}</p>{f'{NEWLINE}{focusedVerses}' if focusedVerses else ''}
<p class="note" id="CompanionWebsiteNote"><small>Note: With the help of a companion website, these word pages enable you to click through all the way back to photographs of the original manuscripts that the <em>Open English Translation</em> New Testament is translated from.
If you go to the <em>Statistical Restoration</em> Greek page (by clicking on the SR Bible reference above), from there you can click on the original manuscript numbers (e.g., 𝔓1, 01, 02, etc.) in the <i>Witness</i> column there, to see their transcription of the original Greek page.
From there, you can click on the 🔍 magnifying glass icon to view a photograph of the actual leaf of the codex.
This is all part of the commitment of the <em>Open English Translation</em> team to be transparent about all levels of the Bible translation process right back to the original manuscripts.</small></p>{'' if probability else f'{NEWLINE}</div><!--unusedWord-->'}'''
        assert '\\' not in wordsHtml, f"{wordsHtml=}"

        if probability:
            wordsHtml += wordOccurrenceBrowseLink(level,'Grk',columns_string.split('\t'),state)
        wordsHtml += lexicalResourceLinks(level,'Grk',state,wordFields=columns_string.split('\t'))

        if probability: # Now list all the other places where this same Greek word is used
            # other_count = 0
            if numWordOETGlossesList > 1:
                wordOETGlossesStr = tidyGlossOfGreekWord( ', '.join( wordOETGlossesStrList ) )
            thisWordNumberList = state.OETRefData['NTFormUsageDict'][(greekWord,roleLetter,morphology)]
            if len(thisWordNumberList) > 150: # too many to list
                maxWordsToShow = 50
                wordsHtml = f'{wordsHtml}\n<h2>Showing the first {maxWordsToShow} out of {len(thisWordNumberList):,} uses of this word form {greekWord} <small>({tidyRoleMorphology})</small> in the Greek originals</h2>'
                if numWordOETGlossesList > 1:
                    wordsHtml = f'''{wordsHtml}\n<p class="summary">In the <em>OET-LV</em>, the word form ‘{greekWord}’ <small>({tidyRoleMorphology})</small> has {numWordOETGlossesList:,} different glosses: {wordOETGlossesStr}.</p>'''
                    if wordVLTGlossesList != wordOETGlossesList:
                        wordsHtml = f'''{wordsHtml}\n<p class="summary"><small>(In <span title="the forthcoming Verified Literal Translation">the VLT</span>, the word form ‘{greekWord}’ <small>({tidyRoleMorphology})</small> has {len(wordVLTGlossesList):,} different glosses: ‘<b>{"</b>’, ‘<b>".join(wordVLTGlossesList)}</b>’)</small>.</p>'''
                else:
                    assert wordOETGlossesList == [OETGlossWordsStr], f"{wordOETGlossesList}  vs {[OETGlossWordsStr]}"
                    wordsHtml = f'{wordsHtml}\n<p class="summary">In the <em>OET-LV</em>, the word form ‘{greekWord}’ <small>({tidyRoleMorphology})</small> is always and only glossed as ‘<b>{OETGlossWordsStr}</b>’.</p>'
                    if VLTGlossWordsStr != OETGlossWordsStr:
                        wordsHtml = f'{wordsHtml}\n<p class="summary"><small>(In <span title="the forthcoming Verified Literal Translation">the VLT</span>, the word form ‘{greekWord}’ <small>({tidyRoleMorphology})</small> was always and only glossed as ‘<b>{VLTGlossWordsStr}</b>’)</small>.</p>'
            else: # we can list all uses of the word
                maxWordsToShow = 150
                if len(thisWordNumberList) == 1:
                    wordsHtml = f'{wordsHtml}\n<h2>Only use of this word form {greekWord} <small>({tidyRoleMorphology})</small> in the Greek originals</h2>'
                    # grkLemmaWordRowsList = state.OETRefData['NTLemmaDict'][lemma]
                    # lemmaFormsList = sorted( state.OETRefData['NTLemmaFormsDict'][lemma] )
                    # if len(grkLemmaWordRowsList) == 1:
                    #     # print( f"{ref} '{greek}' ({glossWords}) {lemma=} {grkLemmaWordRowsList=} {grkLmmaFormsList=} {lemmaGlossesList=}" )
                    #     assert len(lemmaFormsList) == 1
                    #     assert len(lemmaGlossesList) == 1
                    #     html = f'''{html.replace(lemmaLink, f'{lemmaLink}<sup>*</sup>')}\n<p class="note"><sup>*</sup>Note: This is also the only occurrence of the word root <small>(lemma)</small> '{lemma}' in the Greek originals.</p>'''
                else:
                    wordsHtml = f'{wordsHtml}\n<h2>All uses ({len(thisWordNumberList):,}) of this word form {greekWord} <small>({tidyRoleMorphology})</small> in the Greek originals</h2>'
                if numWordOETGlossesList > 1:
                    wordsHtml = f'''{wordsHtml}\n<p class="summary">In the <em>OET-LV</em>, the word form ‘{greekWord}’ <small>({tidyRoleMorphology})</small> has {numWordOETGlossesList:,} different glosses: {wordOETGlossesStr}.</p>'''
                    if wordVLTGlossesList != wordOETGlossesList:
                        wordsHtml = f'''{wordsHtml}\n<p class="summary"><small>(In <span title="the forthcoming Verified Literal Translation">the VLT</span>, the word form ‘{greekWord}’ <small>({tidyRoleMorphology})</small> has {len(wordVLTGlossesList):,} different glosses: ‘<b>{"</b>’, ‘<b>".join(wordVLTGlossesList)}</b>’)</small>.</p>'''
                else:
                    assert wordOETGlossesList == [formattedOETGlossWords], f"{gg} {BBB} {C}:{V} {greekWord=} {roleLetter=} {morphology=}: {wordOETGlossesList}  vs {[formattedOETGlossWords]}"
                    wordsHtml = f'{wordsHtml}\n<p class="summary">In the <em>OET-LV</em>, the word form ‘{greekWord}’ <small>({tidyRoleMorphology})</small> is always and only glossed as ‘<b>{tidyGlossOfGreekWord(formattedOETGlossWords)}</b>’.</p>'
                    if formattedVLTGlossWords != formattedOETGlossWords:
                        wordsHtml = f'{wordsHtml}\n<p class="summary"><small>(In <span title="the forthcoming Verified Literal Translation">the VLT</span>, the word form ‘{greekWord}’ <small>({tidyRoleMorphology})</small> was always and only glossed as ‘<b>{formattedVLTGlossWords}</b>’)</small>.</p>'
            wordsHtml = f'''{wordsHtml}\n{rvRenderingsSummaryHtml(thisWordNumberList, state.OETRefData['OETRVRenderings'].get(GreekWordFileName,{}), f'the word form ‘{greekWord}’ <small>({tidyRoleMorphology})</small>')}'''
            displayCounter = 0 # Don't use enumerate on the next line, because there is a condition inside the loop
            for oN in thisWordNumberList:
                # if oN==gg: continue # don't duplicate the word we're making the page for
                oWordRef, _oGreekWord, _oSRLemma, _oGrkLemma, _oVLTGlossWords, oOETGlossWords, _oGlossCaps,_oProbability, _oExtendedStrongs, _oRoleLetter, _oMorphology, _oTagsStr = state.OETRefData['word_tables'][GreekWordFileName][oN].split( '\t' )
                oFormattedContextGlossWords = formatNTContextSpansOETGlossWords( oN, state )
                oBBB, oCVW = oWordRef.split( '_', 1 )
                oC, oVW = oCVW.split( ':', 1 )
                oV, oW = oVW.split( 'w', 1 )
                oTidyBBB = getOETTidyBBB( oBBB )
                oTidyBBBwithNotes = getOETTidyBBB( oBBB, addNotes=True )
                oTidyBbbb = getOETTidyBBB( oBBB, titleCase=True, allowFourChars=True )
                oTidyBbbbWithNotes = getOETTidyBBB( oBBB, titleCase=True, allowFourChars=True, addNotes=True )
                # if other_count == 0:
                translation = '<small>(no English gloss here)</small>' if oOETGlossWords=='-' else f'''‘{tidyGlossOfGreekWord(oFormattedContextGlossWords)}’'''
                oOET_LV_verse_HTML = oOET_RV_verse_HTML = None
                if not state.TEST_MODE_FLAG or oBBB in state.preloadedBibles['OET-RV']:
                    oOET_LV_verse_HTML, oOET_RV_verse_HTML = get_focused_OET_verse_HTML(
                        level, oBBB, oC, oV, f'GrkWrd/{getGreekWordpageFilename(oN,state)}' )
                wordsHtml = f'''{wordsHtml}\n<p class="wordLine"><a title="View OET {oTidyBBB} text" href="{'../'*level}OET/byC/{oBBB}_C{oC}.htm#C{oC}V{oV}">{oTidyBbbbWithNotes} {oC}:{oV}</a>''' \
f''' {translation} <a title="Go to Statistical Restoration Greek page" href="https://GreekCNTR.org/collation/?v={CNTR_BOOK_ID_MAP[oBBB]}{oC.zfill(3)}{oV.zfill(3)}">SR GNT {oTidyBbbbWithNotes} {oC}:{oV} word {oW}</a></p>{f'\n{oOET_LV_verse_HTML}' if oOET_LV_verse_HTML else ''}{f'\n{oOET_RV_verse_HTML}' if oOET_RV_verse_HTML else ''}''' \
                    if not state.TEST_MODE_FLAG or oBBB in state.preloadedBibles['OET-RV'] else \
                    f'''{wordsHtml}\n<p class="wordLine">{oTidyBbbbWithNotes} {oC}:{oV}''' \
f''' {translation} <a title="Go to Statistical Restoration Greek page" href="https://GreekCNTR.org/collation/?v={CNTR_BOOK_ID_MAP[oBBB]}{oC.zfill(3)}{oV.zfill(3)}">SR GNT {oTidyBbbbWithNotes} {oC}:{oV} word {oW}</a></p>{f'\n{oOET_LV_verse_HTML}' if oOET_LV_verse_HTML else ''}{f'\n{oOET_RV_verse_HTML}' if oOET_RV_verse_HTML else ''}'''
                # other_count += 1
                # if other_count >= 120:
                #     html = f'{html}\n<p class="summary">({len(thisWordNumberList)-other_count-1:,} more examples not listed)</p>'
                #     break
                displayCounter += 1
                if displayCounter >= maxWordsToShow: break
            if len(lemmaGlossesList) > numWordOETGlossesList:
                wordsHtml = f'''{wordsHtml}\n<p class="lemmaGlossesSummary">The various word forms of the root word (lemma) ‘{lemmaLink}’ {f"""have {len(lemmaGlossesList):,} different glosses: ‘<b>{tidyGlossOfGreekWord("</b>’, ‘<b>".join(lemmaGlossesList))}</b>’""" if len(lemmaGlossesList)>1 else f"have only one gloss: ‘<b>{tidyGlossOfGreekWord(lemmaGlossesList[0])}</b>’"}.</p>'''
            elif len(thisWordNumberList) == 1:
                grkLemmaWordRowsList = state.OETRefData['NTLemmaDict'][SRLemma]
                grkLemmaFormsList = state.OETRefData['NTLemmaFormsDict'][SRLemma]
                if len(grkLemmaWordRowsList) == 1:
                    # print( f"{ref} '{greek}' ({glossWords}) {lemma=} {grkLemmaWordRowsList=} {grkLemmaFormsList=} {lemmaGlossesList=}" )
                    assert len(grkLemmaFormsList) == 1
                    assert len(lemmaGlossesList) == 1
                    wordsHtml = f'''{wordsHtml.replace(lemmaLink, f'{lemmaLink}<sup>*</sup>', 1)}\n<p class="note"><sup>*</sup>Note: This is also the only occurrence of the word root <small>(lemma)</small> ‘{SRLemma}’ in the Greek originals.</p>'''

            if mainGlossWord not in COMMON_ENGLISH_WORDS_LIST: # Ignore the most common words
                # List other words that are glossed similarly
                try:
                    similarWords = (mainGlossWord,) + SIMILAR_GLOSS_WORDS_DICT[mainGlossWord]
                    # print( f"      {mainGlossWord=} {similarWords=}")
                except KeyError: similarWords = (mainGlossWord,)
                extraHTMLList = []
                extraWordSet, extraLemmaSet = set(), set()
                for similarWord in similarWords:
                    nList = state.OETRefData['OETNTGlossWordDict'][similarWord]
                    # print( f'''    {n} {ref} {greekWord} '{mainGlossWord}' {f'{similarWord=} ' if similarWord!=mainGlossWord else ''}({len(nList)}) {nlist[:8]=}{'…' if len(nList)>8 else ''}''' )
                    if len(nList) > 1:
                        if similarWord==mainGlossWord: assert gg in nList
                        if len(nList)>400 and BibleOrgSysGlobals.verbosityLevel >= 4:
                            dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"create_Greek_word_pages has EXCESSIVE {len(nList):,} entries for '{mainGlossWord}' from {similarWord=}")
                        for thisN in nList:
                            # if thisN == gg: continue # That's the current word row
                            eWordRef, eGreekWord, eSRLemma, _eGrkLemma, _eVLTGlossWordsStr, _eOETGlossWordsStr, _eGlossCaps, _eProbability, _eExtendedStrongs, eRoleLetter, eMorphology, _eTagsStr = state.OETRefData['word_tables'][GreekWordFileName][thisN].split( '\t' )
                            if eRoleLetter == 'None': eRoleLetter = None
                            if eMorphology == 'None': eMorphology = None
                            if eGreekWord!=greekWord or eRoleLetter!=roleLetter or eMorphology!=morphology:
                                eBBB, eCVW = eWordRef.split( '_', 1 )
                                eC, eVW = eCVW.split( ':', 1 )
                                eV, eW = eVW.split( 'w', 1 )
                                eTidyBBB = getOETTidyBBB( eBBB )
                                eTidyBbbb = getOETTidyBBB( eBBB, titleCase=True, allowFourChars=True )

                                eGreekPossibleLink = f'<a title="Go to word page" href="../GrkWrd/{getGreekWordpageFilename(thisN, state )}#Top">{eGreekWord}</a>' if not state.TEST_MODE_FLAG or state.ALL_TEST_REFERENCE_PAGES_FLAG or eBBB in state.TEST_BOOK_LIST else eGreekWord
                                eLemmaLink = f'<a title="View Greek root word" href="../GrkLem/{eSRLemma}.htm#Top">{eSRLemma}</a>' if eSRLemma!=SRLemma else ''
                                eFormattedContextGlossWords = tidyGlossOfGreekWord( formatNTContextSpansOETGlossWords( thisN, state ) )
                                assert '\\' not in eFormattedContextGlossWords, f"{gg=} {eFormattedContextGlossWords=}"
                                eTidyRoleMorphology = eTidyMorphology = '' #= eMoodField = eTenseField = eVoiceField = ePersonField = eCaseField = eGenderField = eNumberField = ''
                                if eMorphology:
                                    assert len(eMorphology) == 7, f"Got {eWordRef} '{eGreekWord}' morphology ({len(eMorphology)}) = '{eMorphology}'"
                                    eTidyMorphology = eMorphology[4:] if eMorphology.startswith('····') else eMorphology
                                    eTidyRoleMorphology = f'{eRoleLetter}-{eTidyMorphology}'
                                    usedRoleLetters.add( eRoleLetter )
                                    if eTidyMorphology != '···': usedMorphologies.add( eTidyMorphology )
                                else:
                                    eTidyRoleMorphology = eRoleLetter
                                eOET_LV_verse_HTML = eOET_RV_verse_HTML = None
                                if not state.TEST_MODE_FLAG or eBBB in state.preloadedBibles['OET-RV']:
                                    eOET_LV_verse_HTML, eOET_RV_verse_HTML = get_focused_OET_verse_HTML(
                                        level, eBBB, eC, eV, f'GrkWrd/{getGreekWordpageFilename(thisN,state)}' )
                                extraHTMLList.append( f'''<p class="wordLine"><a title="View OET {eTidyBBB} text" href="{'../'*level}OET/byC/{eBBB}_C{eC}.htm#C{eC}V{eV}">{eTidyBBB} {eC}:{eV}</a>'''
f''' <b>{eGreekPossibleLink}</b> ({transliterate_Greek(eGreekWord)}) <small>{eTidyRoleMorphology}</small>{f' Lemma={eLemmaLink}' if eLemmaLink else ''}'''
f''' ‘{eFormattedContextGlossWords}’'''
f''' <a title="Go to Statistical Restoration Greek page" href="https://GreekCNTR.org/collation/?v={CNTR_BOOK_ID_MAP[eBBB]}{eC.zfill(3)}{eV.zfill(3)}">SR GNT {eTidyBbbb} {eC}:{eV} word {eW}</a></p>{f'\n{eOET_LV_verse_HTML}' if eOET_LV_verse_HTML else ''}{f'\n{eOET_RV_verse_HTML}' if eOET_RV_verse_HTML else ''}'''
                                    if not state.TEST_MODE_FLAG or eBBB in state.preloadedBibles['OET-RV'] else
                                        f'''<p class="wordLine">{eTidyBBB} {eC}:{eV} ‘{eGreekPossibleLink}’ <small>({eTidyRoleMorphology})</small>{f' Lemma={eLemmaLink}' if eLemmaLink else ''}''' \
f''' ‘{eFormattedContextGlossWords}’''' \
f''' <a title="Go to Statistical Restoration Greek page" href="https://GreekCNTR.org/collation/?v={CNTR_BOOK_ID_MAP[eBBB]}{eC.zfill(3)}{eV.zfill(3)}">SR GNT {eTidyBbbb} {eC}:{eV} word {eW}</a></p>{f'\n{eOET_LV_verse_HTML}' if eOET_LV_verse_HTML else ''}{f'\n{eOET_RV_verse_HTML}' if eOET_RV_verse_HTML else ''}''' )
                                extraWordSet.add( eGreekPossibleLink )
                                extraLemmaSet.add( eLemmaLink if eLemmaLink else lemmaLink )
                if extraHTMLList:
                    wordsHtml = f'''{wordsHtml}\n<h2 class="otherGreek">Greek words ({len(extraHTMLList):,}) other than {greekWord} <small>({tidyRoleMorphology})</small> with a gloss related to ‘{mainGlossWord}’</h2>'''
                    if len(extraHTMLList) > 10:
                        wordsHtml = f'''{wordsHtml}\n<p class="summary">Have {len(extraWordSet):,} other words{f" ({', '.join(extraWordSet)})" if len(extraWordSet)<30 else ''} with {len(extraLemmaSet):,} lemma{'' if len(extraLemmaSet)==1 else 's'} altogether ({', '.join(sorted(extraLemmaSet))})</p>'''
                    wordsHtml = f'''{wordsHtml}\n{NEWLINE.join(extraHTMLList)}'''
        assert '\\' not in wordsHtml, f"{wordsHtml=}"
        assert '</span>C1.htm' not in wordsHtml, f"{wordsHtml=}"

        keyHtml = ''
        if usedRoleLetters or usedMorphologies: # Add a key at the bottom
            for usedRoleLetter in sorted( usedRoleLetters ):
                roleName = CNTR_ROLE_NAME_DICT[usedRoleLetter]
                try: roleNameField = GREEK_ROLE_TYPE_TABLE[roleName] # returns a link to the UGG
                except KeyError: roleNameField = roleName
                keyHtml = f'{keyHtml} <b>{usedRoleLetter}</b>={roleNameField}'
            for usedMorphology in sorted( usedMorphologies ):
                try:
                    morphDesc = CNTR_MORPHOLOGY_NAME_DICT[usedMorphology.upper()]
                    keyHtml = f"{keyHtml}  <b>{usedMorphology}</b>={_link_greek_morphology_desc_to_grammar_pages(morphDesc)}"
                except KeyError:
                    logging.warning( f"create_Greek_word_pages: Missing {usedMorphology=}")
            if keyHtml:
                keyHtml = f'\n<p class="key" id="Key"><b>Key</b>:{keyHtml}</p>'

        # Now put it all together
        metadata = wordMetadata('Greek', BBB, C, V, W, greekWord, formattedOETGlossWords or formattedVLTGlossWords,
                                variant=not probability)
        top = makeTop(level, None, 'word', None, state, metadata=metadata) \
                .replace( 'par/"', f'par/{BBB}/C{C}V{V}.htm#Top"' )
        wordsHtml = f'''{top}{add_reference_colour_key(wordsHtml, level, before=NEWLINE+'<p class="note" id="CompanionWebsiteNote">')}{keyHtml}{makeBottom( level, None, 'word' )}'''
        wordsHtml = mapHtmlLinks(wordsHtml, 'OET-LV', level, state, segmentType='reference')
        assert checkHtml( 'GreekWordPage', wordsHtml )
        filepath = outputFolderPath.joinpath( output_filename )
        assert not filepath.is_file(), f"{filepath=}" # Check that we're not overwriting anything
        with open( filepath, 'wt', encoding='utf-8' ) as html_output_file:
            html_output_file.write( wordsHtml )
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
            vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"      Wrote {len(wordsHtml):,} characters to {output_filename}" )
        return True
# end of createOETReferencePages.create_Greek_word_page


def _create_Greek_word_page_MP( parameters ): # Used by create_Greek_word_pages
    """
    Multiprocessing version! (forked children inherit our module-level state copy-on-write)

    Parameter is a 7-tuple containing the parameters (WITHOUT state -- use the inherited one).
    Returns a (result, strongsNumbersUsed, greekLemmasUsed) 3-tuple because changes that a
        child process makes to the inherited state are lost on exit.
    """
    strongsAccumulator, lemmasAccumulator = [], []
    result = create_Greek_word_page( *parameters, state, strongsAccumulator, lemmasAccumulator )
    return result, strongsAccumulator, lemmasAccumulator
# end of createOETReferencePages._create_Greek_word_page_MP


def create_Greek_lemma_pages( level:int, outputFolderPath:Path, state:State ) -> None:
    """
    These end up in OBD/ref/GrkLem/abc.htm

    TODO: Add related lemma info (not just prefixed ones, but adding synonyms, etc.)
    """
    if BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 5: fnPrint( DEBUGGING_THIS_MODULE, f"create_Greek_lemma_pages( {outputFolderPath}, {state.BibleVersions} )" )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  Making {len(state.OETRefData['NTLemmaDict']):,} Greek lemma pages…" )

    try: os.makedirs( outputFolderPath )
    except FileExistsError: pass # it was already there


    lemmaList = sorted( [lemma for lemma in state.OETRefData['NTLemmaDict']] )

    # Now make a page for each Greek lemma (including the variants not used in the translation)
    lemmaLinks:list[str] = [] # Used below to make an index page
    testFilterFlag = state.TEST_MODE_FLAG and not state.ALL_TEST_REFERENCE_PAGES_FLAG

    # Precompute the previous/next links for every lemma page. This produces exactly the same
    #  results as the old in-loop searches (including their quirk of never linking back to the
    #  very first lemma), just computed in one pass here so that the (possibly forked) page
    #  builders can be completely independent.
    prevUsedIndexes:list = [None] * len(lemmaList)
    nextUsedIndexes:list = [None] * len(lemmaList)
    if testFilterFlag: # Only the used lemmas get pages, so we search for the nearest ones
        usedGrkLemmasSet = state.OETRefData['usedGrkLemmas']
        lastUsedIndex = None
        for i,lEntry in enumerate( lemmaList ):
            prevUsedIndexes[i] = lastUsedIndex
            if i >= 1 and state.OETRefData['NTGreekLemmaDict'][lEntry] in usedGrkLemmasSet:
                lastUsedIndex = i
        nextUsedIndex = None
        for i in range( len(lemmaList)-1, -1, -1 ):
            nextUsedIndexes[i] = nextUsedIndex
            if state.OETRefData['NTGreekLemmaDict'][lemmaList[i]] in usedGrkLemmasSet:
                nextUsedIndex = i
    else:
        for i in range( 2, len(lemmaList) ): prevUsedIndexes[i] = i - 1
        for i in range( len(lemmaList)-1 ): nextUsedIndexes[i] = i + 1

    # Build the task list (used by both the multiprocessing and sequential paths below)
    parameters, taskMetaList = [], []
    for lemmaIndex,lemma in enumerate( lemmaList ):
        if testFilterFlag and state.OETRefData['NTGreekLemmaDict'][lemma] not in state.OETRefData['usedGrkLemmas']:
            continue # Don't make this page
        prevLI, nextLI = prevUsedIndexes[lemmaIndex], nextUsedIndexes[lemmaIndex]
        prevLink = f'<b><a title="Previous lemma" href="{lemmaList[prevLI]}.htm#Top">←</a></b> ' if prevLI is not None else ''
        nextLink = f' <b><a title="Next lemma" href="{lemmaList[nextLI]}.htm#Top">→</a></b>' if nextLI else ''
        parameters.append( (level, lemmaIndex, lemma, prevLink, nextLink, outputFolderPath, f'{lemma}.htm') )
        taskMetaList.append( (f'{lemma}.htm', lemma) )

    if BibleOrgSysGlobals.maxProcesses > 1 \
    and not BibleOrgSysGlobals.alreadyMultiprocessing: # Process all the lemma pages with different processes
        # NOTE: We use an explicit 'fork' context because Python 3.14 changed the default start method
        #        to 'forkserver' which would NOT inherit our huge module-level state (12 GiB of Bibles).
        #        Forked children share that memory copy-on-write, so this costs almost nothing extra.
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  Creating {len(parameters):,} Greek lemma pages using {BibleOrgSysGlobals.maxProcesses} forked processes…" )
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, "    NOTE: Outputs (including error and warning messages) from various lemmas may be interspersed." )
        results = runParallelPages(_create_Greek_lemma_page_MP, parameters,
            taskNames=[str(p[1]) for p in parameters])
        assert len(results) == len(parameters)
    else: # no multi-processing
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"Creating {len(parameters):,} Greek lemma pages sequentially…" )
        results = []
        for n,oneParameterSet in enumerate( parameters, start=1 ):
            results.append( create_Greek_lemma_page( *oneParameterSet ) )
            if n % 500 == 0:
                if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
                    vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"      {n:,} made out of {len(parameters):,}…" )

    for n,(result,(output_filename,lemma)) in enumerate( zip(results,taskMetaList), start=1 ):
        assert result, f"{n} {output_filename} {lemma}"
        label = prepareLexicalAssociations(state)['lemmaLabels'].get(('Grk',lemma),lemma)
        glosses = sorted(state.OETRefData['NTLemmaOETGlossesDict'][lemma],
            key=lambda gloss:(-state.OETRefData['NTLemmaOETGlossesCountDict'].get((lemma,gloss),0),gloss))
        lemmaLinks.append(lemmaIndexLink(output_filename,label,glosses))
        # if n % 1_000 == 0:
        #     vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"      {n:,} lemma page links collected out of {len(taskMetaList):,}…" )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"      Created {len(lemmaLinks):,}{f'/{len(lemmaList):,}' if len(lemmaLinks) < len(lemmaList) else ''} Greek lemma pages." )

    # Create index page for this folder
    filename = 'index.htm'
    filepath = outputFolderPath.joinpath( filename )
    metadata = lexicalIndexMetadata('Greek', 'lemma', len(lemmaLinks))
    top = makeTop(level, None, 'lemmaIndex', None, state, metadata=metadata)
    indexText = ' '.join( lemmaLinks )
    indexHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><a href="../HebWrd/index.htm#Top">Hebrew words index</a> <a href="../HebWrd/transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><a href="../HebLem/index.htm#Top">Hebrew lemmas index</a> <a href="../HebLem/transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><a href="../HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="../GrkWrd/index.htm#Top">Greek words index</a> <a href="../GrkWrd/transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><span class="selectedBook">Greek lemmas index</span> <a href="transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><a href="../GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="../Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <a href="../Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <a href="../Per/index.htm#Top">All people index</a> <a href="../Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="../Stats/index.htm#Top">Bible statistics</a></p>
<h1 id="Top">Greek Lemmas Index ({len(lemmaLinks):,})</h1>
{filterableIndex(level,'<p>'+indexText+'</p>',outputFolder=outputFolderPath,stem=filepath.stem,metadata=metadata,testMode=state.TEST_MODE_FLAG)}
{makeBottom( level, None, 'lemmaIndex' )}'''
    assert checkHtml( 'lemmaIndex', indexHtml )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )

    # Create transliterated index page for this folder
    filename = 'transIndex.htm'
    filepath = outputFolderPath.joinpath( filename )
    metadata = lexicalIndexMetadata('Greek', 'lemma', len(lemmaLinks), transliterated=True)
    top = makeTop(level, None, 'lemmaIndex', None, state, metadata=metadata)
    indexText = transliterateIndexLinks(indexText,transliterate_Greek)
    indexHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><a href="../HebWrd/index.htm#Top">Hebrew words index</a> <a href="../HebWrd/transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><a href="../HebLem/index.htm#Top">Hebrew lemmas index</a> <a href="../HebLem/transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><a href="../HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="../GrkWrd/index.htm#Top">Greek words index</a> <a href="../GrkWrd/transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><a href="index.htm">Greek lemmas index</a> <span class="selectedBook">Transliterated Greek lemmas index</span></p>
<p class="note"><a href="../GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="../Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <a href="../Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <a href="../Per/index.htm#Top">All people index</a> <a href="../Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="../Stats/index.htm#Top">Bible statistics</a></p>
<h1 id="Top">Greek Lemmas Index ({len(lemmaLinks):,})</h1>
{filterableIndex(level,'<p>'+indexText+'</p>',outputFolder=outputFolderPath,stem=filepath.stem,metadata=metadata,testMode=state.TEST_MODE_FLAG)}
{makeBottom( level, None, 'lemmaIndex' )}'''
    assert checkHtml( 'lemmaIndex', indexHtml )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )

    del state.OETRefData['usedGrkLemmas']
# end of createOETReferencePages.create_Greek_lemma_pages


def create_Greek_lemma_page( level:int, lemmaIndex:int, lemma:str, prevLink:str, nextLink:str, outputFolderPath:Path, output_filename:str ) -> bool:
        """
        Makes the one Greek lemma page (extracted from create_Greek_lemma_pages so that it can
            also be called by forked worker processes -- they inherit our module-level state).
        Assumes any TEST_MODE filtering has already been done by the caller.
        Returns True when the page has been written.
        """
        if BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 5: fnPrint( DEBUGGING_THIS_MODULE, f"create_Greek_lemma_page( {level}, {lemmaIndex}, {lemma}, ..., {output_filename} ... )" )
        lemmaList = sorted( [lemma for lemma in state.OETRefData['NTLemmaDict']] ) # was a local of create_Greek_lemma_pages before the multiprocessing extraction
        grkLemma = state.OETRefData['NTGreekLemmaDict'][lemma]
        grkLemmaWordRowsList = state.OETRefData['NTLemmaDict'][lemma]
        grkLemmaFormsList = sorted( state.OETRefData['NTLemmaFormsDict'][lemma], key=lambda t3: -state.OETRefData['NTLemmaFormsCountDict'][(lemma,*t3)] )
        numGrkLemmaOETGlossesList = len( state.OETRefData['NTLemmaOETGlossesDict'][lemma] )
        grkLemmaOETGlossesList = sorted( state.OETRefData['NTLemmaOETGlossesDict'][lemma] ) # Only used for comparison later with grkLemmaVLTGlossesList
        rankedGlosses = sorted(grkLemmaOETGlossesList,
            key=lambda gloss: (-state.OETRefData['NTLemmaOETGlossesCountDict'][(lemma,gloss)], gloss))
        grkLemmaOETGlossesStrList = [f'‘<b>{lemmaGloss}</b>’({state.OETRefData["NTLemmaOETGlossesCountDict"][(lemma,lemmaGloss)]:,})'
                                     for lemmaGloss in rankedGlosses]
        grkLemmaVLTGlossesList = sorted( state.OETRefData['NTLemmaVLTGlossesDict'][lemma] )
        usedRoleLetters, usedMorphologies = set(), set()

        lemmasHtml = f'''<h1 id="Top">Greek root word <small>(lemma)</small> ‘{grkLemma}’ ({lemma})</h1>
{lexicalResourceLinks(level,'Grk',state,lemma=lemma)}<p class="pgNav">{prevLink}<b>{lemma}</b> <a title="Go to Greek word index" href="index.htm">⌂</a>{nextLink}</p>
<p class="btnBar"><button type="button" id="wordsButton" title="Hide/Show word lines" onclick="hide_show_words()">Hide words</button> <button type="button" id="versesButton" title="Hide/Show verse lines" onclick="hide_show_verses()">Hide verses</button></p>
<p class="summary">This root form (lemma) ‘{grkLemma}’ is used in {'only one form' if len(grkLemmaFormsList)==1 else f'{len(grkLemmaFormsList):,} different forms'} in the Greek originals: {', '.join([f'<a title="View Greek word form" href="../GrkWrd/{getGreekWordpageFilename(getFirstGreekWordNumber(grk,roleLetter,morph), state )}#Top">{grk}</a> <small>({state.OETRefData['NTLemmaFormsCountDict'][(lemma,grk,roleLetter,morph)]:,}, {roleLetter}-{morph[4:] if morph.startswith("....") else morph})</small>' for grk,roleLetter,morph in grkLemmaFormsList])}.</p>
<p class="summary">In the <em>OET-LV</em>, it is glossed in {'only one way' if numGrkLemmaOETGlossesList==1 else f'{numGrkLemmaOETGlossesList:,} different ways'}: {tidy_Greek_lemma_gloss(', '.join(grkLemmaOETGlossesStrList))}.</p>'''
        if grkLemmaVLTGlossesList != grkLemmaOETGlossesList:
            lemmasHtml = f'''{lemmasHtml}<p class="summary"><small>(In <span title="the forthcoming Verified Literal Translation">the VLT</span>, it was glossed in {'only one way' if len(grkLemmaVLTGlossesList)==1 else f'{len(grkLemmaVLTGlossesList):,} different ways'}: ‘<b>{"</b>’, ‘<b>".join(grkLemmaVLTGlossesList)}</b>’.)</small></p>'''
        lemmasHtml = f'''{lemmasHtml}\n{rvRenderingsSummaryHtml(grkLemmaWordRowsList, state.OETRefData['OETRVRenderings'].get(GreekWordFileName,{}))}'''

        lemmasHtml += lemmaOccurrenceSummary(level,'Grk',lemma,state)
        lemmasHtml = f"{lemmasHtml}\n{_make_greek_lemma_HTML_segment(lemma, grkLemmaWordRowsList, level, usedRoleLetters, usedMorphologies)}{LEMMA_COLOUR_KEY_MARKER}"

        # Consider related lemmas, e.g., with or without prefix
        this_extended_lemma_list = [lemma]
        for mm, this_second_lemma in enumerate( lemmaList ):
            if this_second_lemma and len(this_second_lemma)>1 and this_second_lemma not in this_extended_lemma_list:
                prefix = None
                if this_second_lemma.endswith( lemma ):
                    prefix = this_second_lemma[:len(this_second_lemma)-len(lemma)]
                elif lemma.endswith( this_second_lemma ):
                    prefix = lemma[:len(lemma)-len(this_second_lemma)]
                if prefix and len(prefix) < 6:
                    if prefix in KNOWN_GREEK_PREFIXES:
                        # print(f"create_Greek_lemma_pages also got lemma '{this_second_lemma}' with prefix '{prefix}' (cf. '{lemma}')")
                        grkLemmaWordRowsList = state.OETRefData['NTLemmaDict'][this_second_lemma]
                        # lemmaFormsList = sorted( state.OETRefData['NTLemmaFormsDict'][this_second_lemma] )
                        # lemmaGlossesList = sorted( state.OETRefData['NTLemmaOETGlossesDict'][this_second_lemma] )
                        this_second_lemma_link = f'<a title="Go to lemma page" href="{this_second_lemma}.htm#Top">{this_second_lemma}</a>'
                        if len(this_extended_lemma_list) == 1:
                            lemmasHtml = f"{lemmasHtml}\n<h1>Other possible lexically-related lemmas</h1>"
                        lemmasHtml = f'''{lemmasHtml}
<h2>Greek root word <small>(lemma)</small> ‘{this_second_lemma}’ <small>with prefix=‘{prefix}’</small></h2>
{_make_greek_lemma_HTML_segment(this_second_lemma_link, grkLemmaWordRowsList, level, usedRoleLetters, usedMorphologies)}'''
                        this_extended_lemma_list.append( this_second_lemma )
                    # else:
                    #     print(f"create_Greek_lemma_pages ignored potential lemma '{this_second_lemma}' with unrecognised prefix '{prefix}' (cf. '{lemma}')")
        # if len(this_extended_lemma_list) > 1:
        #     print( f"Got {this_extended_lemma_list=}" )

        # Consider other lemmas with similar English glosses
        similarLemmaSet = set()
        for lemmaGloss in grkLemmaOETGlossesList:
            if lemmaGloss not in COMMON_ENGLISH_WORDS_LIST: # Ignore the most common words
                # List other lemmas that are glossed similarly
                try:
                    similarWords = (lemmaGloss,) + SIMILAR_GLOSS_WORDS_DICT[lemmaGloss]
                    # print( f"      {lemmaGloss=} {similarWords=} {ll} {lemma=} {lemmaGlossesList=}")
                except KeyError: similarWords = (lemmaGloss,)
                for similarWord in similarWords:
                    for otherLemma,otherLemmaGlosses in state.OETRefData['NTLemmaOETGlossesDict'].items():
                        # NOTE: otherLemmaGlosses contains raw words and well as HTML spans for gloss helpers, etc.
                        if otherLemma != lemma:
                            # print( f"{otherLemma=} {otherLemmaGlosses=}")
                            if similarWord in otherLemmaGlosses:
                                similarLemmaSet.add( otherLemma )
        if similarLemmaSet:
            # print( f"{lemma=} {lemmaGlossesList=} {extraLemmaSet=}" )
            lemmasHtml = f'''{lemmasHtml}
<h1>Lemmas with similar glosses to ‘{grkLemma}’ ({lemma})</h1>'''
            for extraLemma in similarLemmaSet:
                extra_lemma_link = f'<a title="Go to lemma page" href="{extraLemma}.htm#Top">{extraLemma}</a>'
                lemmasHtml = f"{lemmasHtml}\n{_make_greek_lemma_HTML_segment(extra_lemma_link, state.OETRefData['NTLemmaDict'][extraLemma], level, usedRoleLetters, usedMorphologies)}"

        # Consider other lemmas with contrastive English glosses
        contrastiveLemmaSet = set()
        for lemmaGloss in grkLemmaOETGlossesList:
            if lemmaGloss not in COMMON_ENGLISH_WORDS_LIST: # Ignore the most common words
                # List other lemmas that are glossed as antonyms
                try:
                    contrastiveWords = CONTRASTIVE_GLOSS_WORDS_DICT[lemmaGloss]
                    # print( f"      {lemmaGloss=} {contrastiveWords=} {ll} {lemma=} {lemmaGlossesList=}")
                except KeyError: contrastiveWords = []
                for contrastiveWord in contrastiveWords:
                    for otherLemma,otherLemmaGlosses in state.OETRefData['NTLemmaOETGlossesDict'].items():
                        # NOTE: otherLemmaGlosses contains raw words and well as HTML spans for gloss helpers, etc.
                        if otherLemma != lemma:
                            # print( f"{otherLemma=} {otherLemmaGlosses=}")
                            if contrastiveWord in otherLemmaGlosses:
                                assert otherLemma not in similarLemmaSet
                                contrastiveLemmaSet.add( otherLemma )
        if contrastiveLemmaSet:
            # print( f"{lemma=} {lemmaGlossesList=} {extraLemmaSet=}" )
            lemmasHtml = f'''{lemmasHtml}
<h1>Lemmas with contrastive glosses to ‘{grkLemma}’ ({lemma})</h1>'''
            for contrastiveLemma in contrastiveLemmaSet:
                extra_lemma_link = f'<a title="Go to lemma page" href="{contrastiveLemma}.htm#Top">{contrastiveLemma}</a>'
                lemmasHtml = f"{lemmasHtml}\n{_make_greek_lemma_HTML_segment(extra_lemma_link, state.OETRefData['NTLemmaDict'][contrastiveLemma], level, usedRoleLetters, usedMorphologies)}"
        assert '\\' not in lemmasHtml, f"{lemmalemmasHtmlHTML=}"

        keyHtml = ''
        if usedRoleLetters or usedMorphologies: # Add a key at the bottom
            for usedRoleLetter in sorted( usedRoleLetters ):
                roleName = CNTR_ROLE_NAME_DICT[usedRoleLetter]
                try: roleNameField = GREEK_ROLE_TYPE_TABLE[roleName] # returns a link to the UGG
                except KeyError: roleNameField = roleName
                keyHtml = f'{keyHtml} <b>{usedRoleLetter}</b>={roleNameField}'
            for usedMorphology in sorted( usedMorphologies ):
                try:
                    morphDesc = CNTR_MORPHOLOGY_NAME_DICT[usedMorphology.upper()]
                    keyHtml = f"{keyHtml}  <b>{usedMorphology}</b>={_link_greek_morphology_desc_to_grammar_pages(morphDesc)}"
                except KeyError:
                    logging.warning( f"Missing {usedMorphology=}")
            if keyHtml:
                keyHtml = f'\n<p class="key" id="Key"><b>Key</b>:{keyHtml}</p>'

        # Now put it all together
        metadata = lemmaMetadata('Greek', grkLemma, lemma, glossSummary(tidy_Greek_lemma_gloss(g) for g in rankedGlosses))
        top = makeTop(level, None, 'lemma', None, state, metadata=metadata)
        lemmasHtml = f'''{top}{add_reference_colour_key(lemmasHtml, level, before=LEMMA_COLOUR_KEY_MARKER).replace(LEMMA_COLOUR_KEY_MARKER, '')}{keyHtml}{makeBottom( level, None, 'lemma' )}'''
        lemmasHtml = mapHtmlLinks(lemmasHtml, 'OET-LV', level, state, segmentType='reference')
        assert checkHtml( f'GreekLemmaPage for {lemmaIndex} {lemma=}', lemmasHtml )
        filepath = outputFolderPath.joinpath( output_filename )
        assert not filepath.is_file() # Check that we're not overwriting anything
        with open( filepath, 'wt', encoding='utf-8' ) as html_output_file:
            html_output_file.write( lemmasHtml )
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
            vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  Wrote {len(lemmasHtml):,} characters to {output_filename}" )
        return True
# end of createOETReferencePages.create_Greek_lemma_page


def _create_Greek_lemma_page_MP( parameters ): # Used by create_Greek_lemma_pages
    """
    Multiprocessing version! (forked children inherit our module-level state copy-on-write)

    Parameter is a 7-tuple containing the parameters (WITHOUT state -- use the inherited one).
    Returns True because changes that a child process makes to the inherited state are lost
        on exit (and this function doesn\'t need to accumulate anything for the parent).
    """
    result = create_Greek_lemma_page( *parameters )
    return result
# end of createOETReferencePages._create_Greek_lemma_page_MP




NUM_STRONGS_INDEX_ENTRIES = 60


def livenBDBReferences( html:str, level:int, entryKey:str, state:State ) -> str:
    """Link BOS-rendered OSIS citations, preserving BDB's printed labels.

    BDB uses original Hebrew numbering (BOS 'org'), independent of the
    displayed translations. A range links to its beginning; malformed or
    unmappable source references remain readable instead of guessing a URL.
    """
    def replace(match):
        osis, label = match.groups()
        referencePattern = r'([1-3]?[A-Za-z]+)\.([1-9][0-9]*)(?:\.([1-9][0-9]*)(?:![a-z])?)?'
        parsed = re.fullmatch(referencePattern + r'(?:-' + referencePattern + r')?', osis)
        if parsed is None:
            logging.warning(f'BDB {entryKey}: cannot link malformed Scripture reference {osis!r}')
            return match[0]
        try:
            BBB = bos_books_codes_py.osis_book_code_to_bos_book_code(parsed[1], strict=True)
        except KeyError:
            logging.warning(f'BDB {entryKey}: unknown OSIS book in {osis!r}')
            return match[0]
        result = _mapReference('org', state.navigationVersification,
                               (BBB, parsed[2], parsed[3] or '1', None))
        if result.status != MappingStatus.EXACT:
            logging.warning(f'BDB {entryKey}: no exact Scripture mapping for {osis!r}: {result.status}')
            return match[0]
        links = []
        for reference in result.references:
            if state.TEST_MODE_FLAG and reference[0] not in state.TEST_BOOK_LIST:
                continue
            href = referenceHref(level, reference, view='par' if parsed[3] else 'byC')
            links.append(f'<a title="View {osis}" data-vref="mapped" href="{href}">{label}</a>')
        return match[0].replace(f'>{label}</span>', f'>{" / ".join(dict.fromkeys(links))}</span>') if links else match[0]

    return re.sub(r'<span class="ref" data-osis="([^"]+)" title="[^"]*">(.*?)</span>', replace, html)


_strongsPageBibleLexicon:BibleLexicon|None = None # Set by the create_*_Strongs_pages functions below for access by their forked children

def strongOccurrenceExamples(level, code, state):
    """Link native headings and highlight every matching source word in an example."""
    from oetPassages import _namespaceIds
    from referencePassages import _externaliseExcerptJumps
    references = prepareStrongOccurrences(state).get(code,{})
    ordered = orderedReferences(references)
    step = (len(ordered)+49)//50 if len(ordered)>100 else 1
    chosen = ordered[::step]
    description = f'Showing {len(chosen)} of {len(ordered):,} recorded verses, in OET book order.' if step>1 else f'Recorded in {len(ordered):,} verses, in OET book order.'
    bits = [f'<p class="note">{description}</p>']
    language = 'Heb' if code.startswith('H') else 'Grk'
    if browseLink:=occurrenceBrowseLink(level,language,'strong',code,state):
        bits.append(f'<p class="note">{browseLink} by book, form or gloss.</p>')
    filename = getHebrewWordpageFilename if language=='Heb' else getGreekWordpageFilename
    for reference in chosen:
        BBB,C,V = re.split('[_:]',reference)
        paths = tuple(f'{language}Wrd/{filename(row,state)}' for row in references[reference])
        bits.append('<div class="referencePassage">')
        if not state.TEST_MODE_FLAG or BBB in state.preloadedBibles['OET-RV']:
            lv,rv = get_focused_OET_verse_HTML(level,BBB,C,V,paths)
            for version,text in (('OET-LV',lv),('OET-RV',rv)):
                text = _namespaceIds(text,f'{code}_{reference.replace(":","_")}_{version}_')
                bits.append(_externaliseExcerptJumps(text,level,BBB,version,state))
        if links:=occurrenceContextLinks(level,reference,state):
            bits.append(f'<p class="referenceJump">Jump to {links}</p>')
        bits.append('</div>')
    return ''.join(bits)


def create_Hebrew_Strongs_page( level:int, strongsNumber:int, finalStrongsNumber:int, indexDistance:int,
                                outputFolderPath:Path, bibleLexicon:BibleLexicon, state:State ) -> tuple[bool,str|None]:
    """
    Create one individual Hebrew Strong's number page.

    Returns (result,indexEntryHtml), with an index entry for every populated number.
    """
    strongsStr = str( strongsNumber )
    strongsLetterNumberStr = f'H{strongsStr}'
    # dPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    Making Hebrew Strong's {strongsString} page…" )
    output_filename = f'{strongsLetterNumberStr}.htm'
    filepath = outputFolderPath.joinpath( output_filename )

    word = bibleLexicon.getStrongsEntryField(strongsLetterNumberStr, 'word')
    definition = (bibleLexicon.getStrongsEntryField(strongsLetterNumberStr, 'meaning')
                  or bibleLexicon.getStrongsEntryField(strongsLetterNumberStr, 'usage') or '')
    top = makeTop(level, None, 'StrongsPage', None, state, metadata=strongsMetadata(strongsLetterNumberStr, word, definition))

    prevLink = f'<b><a title="Previous entry" href="H{strongsNumber-1}.htm#Top">←</a></b> ' if strongsNumber>1 else ''
    nextLink = f' <b><a title="Next entry" href="H{strongsNumber+1}.htm#Top">→</a></b>' if strongsNumber<finalStrongsNumber else ''

    middle = bibleLexicon.getStrongsEntryHTML( strongsLetterNumberStr ) # Strong's entry
    assert checkHtml( f'Strong\'s-{strongsLetterNumberStr}', middle, segmentOnly=True )
    middle += lexicalResourceLinks(level,'Heb',state,strong=strongsLetterNumberStr)
    bdDrBrEntry = bibleLexicon.getBrDrBrEntryHTML( strongsLetterNumberStr ) # Brown, Driver, Briggs entry
    if bdDrBrEntry:
        bdDrBrEntry = livenBDBReferences( bdDrBrEntry, level, strongsLetterNumberStr, state )
        assert checkHtml( f'BrDrBr-{strongsLetterNumberStr}', bdDrBrEntry, segmentOnly=True )
        middle = f'''{middle}
<h2>Brown, Driver, Briggs lexicon entry</h2>
{bdDrBrEntry}'''
    # Liven internal Strong's references
    middle = livenStrongsRefs( middle )

    indexEntryHtml = strongIndexEntry(strongsLetterNumberStr,bibleLexicon)

    versesHtml = [strongOccurrenceExamples(level,strongsLetterNumberStr,state)]

    pageHtml = f'''{top}
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><a href="../HebWrd/index.htm#Top">Hebrew words index</a> <a href="../HebWrd/transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><a href="../HebLem/index.htm#Top">Hebrew lemmas index</a> <a href="../HebLem/transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><a href="../HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="../GrkWrd/index.htm#Top">Greek words index</a> <a href="../GrkWrd/transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><a href="../GrkLem/index.htm#Top">Greek lemmas index</a> <a href="../GrkLem/transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><a href="../GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="../Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <a href="../Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <a href="../Per/index.htm#Top">All people index</a> <a href="../Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="../Stats/index.htm#Top">Bible statistics index</a></p>
<h1 id="Top">Strong\'s {strongsLetterNumberStr}</h1>
<p class="pgNav">{prevLink}<b>{strongsLetterNumberStr}</b> <a title="Go to Hebrew Strong\'s index" href="index.htm">⌂</a>{nextLink}</p>
<p class="btnBar"><button type="button" id="wordsButton" title="Hide/Show verse refs" onclick="hide_show_words()">Hide verse refs</button> <button type="button" id="versesButton" title="Hide/Show verse lines" onclick="hide_show_verses()">Hide verses</button> <button type="button" id="coloursButton" title="Hide/Show verse colours" onclick="hide_show_colours()">Hide verse colours</button></p>
{middle}{''.join(versesHtml)}
<p>View on <a href="https://BibleHub.com/hebrew/{strongsNumber}.htm">BibleHub</a>.</p>
{makeBottom( level, None, 'StrongsPage' )}'''
    pageHtml = mapHtmlLinks(pageHtml, 'OET-LV', level, state, segmentType='reference')
    assert checkHtml( 'StrongsPage', pageHtml )
    with open( filepath, 'wt', encoding='utf-8' ) as html_output_file:
        html_output_file.write( pageHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  Wrote {len(pageHtml):,} characters to {output_filename}" )

    return True, indexEntryHtml
# end of createOETReferencePages.create_Hebrew_Strongs_page

def _create_Hebrew_Strongs_page_MP( parameters ):
    """
    Multiprocessing version! (forked children inherit our module-level state copy-on-write)

    Parameter is a 5-tuple containing the parameters (WITHOUT state or bibleLexicon -- use the inherited ones).
    Returns the (result,indexEntryHtml) 2-tuple from create_Hebrew_Strongs_page because changes that a
        child process makes to the inherited state are lost on exit.
    """
    # fnPrint( DEBUGGING_THIS_MODULE, f"_create_Hebrew_Strongs_page_MP( {parameters} )" )
    return create_Hebrew_Strongs_page( *parameters, _strongsPageBibleLexicon, state )
# end of ESFMBible._create_Hebrew_Strongs_page_MP

def create_Hebrew_Strongs_pages( level:int, outputFolderPath:Path, bibleLexicon:BibleLexicon, state:State ) -> int:
    """
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  Making Hebrew Strong's pages…" )

    try: os.makedirs( outputFolderPath )
    except FileExistsError: pass # it was already there

    prepareStrongOccurrences(state) # Prepare once before forking page workers.
    indexList = []
    finalStrongsNumber = 8674
    # indexDistance = finalStrongsNumber // NUM_STRONGS_INDEX_ENTRIES
    # print( f"  Hebrew: {finalStrongsNumber=} {NUM_STRONGS_INDEX_ENTRIES=} {indexDistance=}" )
    indexDistance = 150 # was 144 for NUM_STRONGS_INDEX_ENTRIES=60
    numPagesMade = 0
    global _strongsPageBibleLexicon
    _strongsPageBibleLexicon = bibleLexicon # Make it available to our forked children (see wrapper above)
    if BibleOrgSysGlobals.maxProcesses > 1 \
    and not BibleOrgSysGlobals.alreadyMultiprocessing: # Process all the Strong's pages with different processes
        # NOTE: We use an explicit 'fork' context because Python 3.14 changed the default start method
        #        to 'forkserver' which would NOT inherit our huge module-level state (12 GiB of Bibles).
        #        Forked children share that memory copy-on-write, so this costs almost nothing extra.
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  Creating{'' if not state.TEST_MODE_FLAG or state.ALL_TEST_REFERENCE_PAGES_FLAG else ' up to'} {finalStrongsNumber:,} Hebrew Strong's pages using {BibleOrgSysGlobals.maxProcesses} forked processes…" )
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, "    NOTE: Outputs (including error and warning messages) from various words may be interspersed." )

        parameters, taskMetaList = [], []
        for strongsNumber in range( 1, finalStrongsNumber+1 ):
            if state.TEST_MODE_FLAG and not state.ALL_TEST_REFERENCE_PAGES_FLAG:
                if strongsNumber not in state.OETRefData['usedHebStrongsSet']:
                    # print( f"Skipping {strongsLetterNumberString} because not in {list(state.OETRefData['usedHebStrongsSet'])[:20]}")
                    continue
            parameters.append( (level, strongsNumber, finalStrongsNumber, indexDistance, outputFolderPath) )
            taskMetaList.append( strongsNumber )
        assert len(parameters) == len(taskMetaList)
        results = runParallelPages(_create_Hebrew_Strongs_page_MP, parameters,
            taskNames=[str(p[1]) for p in parameters])
        assert len(results) == len(parameters)
        for (result,indexEntryHtml),_unusedStrongNumber in zip( results, taskMetaList ):
            if result: numPagesMade += 1
            if indexEntryHtml is not None: indexList.append( indexEntryHtml )
    else: # no multi-processing
        for strongsNumber in range( 1, finalStrongsNumber+1 ):
            if state.TEST_MODE_FLAG and not state.ALL_TEST_REFERENCE_PAGES_FLAG:
                if strongsNumber not in state.OETRefData['usedHebStrongsSet']:
                    # print( f"Skipping {strongsLetterNumberString} because not in {list(state.OETRefData['usedHebStrongsSet'])[:20]}")
                    continue
            result,indexEntryHtml = create_Hebrew_Strongs_page( level, strongsNumber, finalStrongsNumber, indexDistance, outputFolderPath, bibleLexicon, state )
            if result: numPagesMade += 1
            if indexEntryHtml is not None: indexList.append( indexEntryHtml )

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    Made {numPagesMade:,} {f'out of {finalStrongsNumber:,} ' if numPagesMade<finalStrongsNumber else ''}Hebrew Strong's pages." )

    # Create index page for this Strong's folder
    filename = 'index.htm'
    filepath = outputFolderPath.joinpath( filename )
    top = makeTop(level, None, 'StrongsIndex', None, state, metadata=(
        'Strong’s Hebrew lexicon — number index',
        f'Browse the {len(indexList):,} indexed Strong’s numbers with their Hebrew spellings and transliterations.'))
    indexHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><a href="../HebWrd/index.htm#Top">Hebrew words index</a> <a href="../HebWrd/transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><a href="../HebLem/index.htm#Top">Hebrew lemmas index</a> <a href="../HebLem/transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><span class="selectedBook">Hebrew Strong\'s numbers index</span> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="../GrkWrd/index.htm#Top">Greek words index</a> <a href="../GrkWrd/transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><a href="../GrkLem/index.htm#Top">Greek lemmas index</a> <a href="../GrkLem/transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><a href="../GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="../Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <a href="../Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <a href="../Per/index.htm#Top">All people index</a> <a href="../Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="../Stats/index.htm#Top">Bible statistics index</a></p>
<h1 id="Top">Strong\'s Hebrew Index ({len(indexList):,})</h1>
{filterableIndex(level,'<ul>'+NEWLINE.join(indexList)+'</ul>','li')}
{makeBottom( level, None, 'StrongsIndex' )}'''
    assert checkHtml( 'StrongsIndex', indexHtml )
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )

    try: del state.OETRefData['usedHebStrongsSet']
    except KeyError: pass # ignore if it never existed
# end of createOETReferencePages.create_Hebrew_Strongs_pages function


def create_Greek_Strongs_page( level:int, strongsNumber:int, finalStrongsNumber:int, indexDistance:int,
                                outputFolderPath:Path, bibleLexicon:BibleLexicon, state:State ) -> tuple[bool,str|None]:
    """
    Create one individual Greek Strong's number page.

    Returns (result,indexEntryHtml), with an index entry for every populated number.
    """
    strongsStr = str( strongsNumber )
    strongsLetterNumberStr = f'G{strongsNumber}'
    # dPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    Making Greek Strong's {strongsString} page…" )
    output_filename = f'{strongsLetterNumberStr}.htm'
    filepath = outputFolderPath.joinpath( output_filename )

    word = bibleLexicon.getStrongsEntryField(strongsLetterNumberStr, 'word')
    definition = bibleLexicon.getStrongsEntryField(strongsLetterNumberStr, 'Entry') or ''
    top = makeTop(level, None, 'StrongsPage', None, state, metadata=strongsMetadata(strongsLetterNumberStr, word, definition))

    prevLink = f'<b><a title="Previous entry" href="G{strongsNumber-1}.htm#Top">←</a></b> ' if strongsNumber>1 else ''
    nextLink = f' <b><a title="Next entry" href="G{strongsNumber+1}.htm#Top">→</a></b>' if strongsNumber<finalStrongsNumber else ''

    middle = bibleLexicon.getStrongsEntryHTML( strongsLetterNumberStr )
    # Liven internal Strong's references
    if middle: middle = livenStrongsRefs( middle )

    indexEntryHtml = strongIndexEntry(strongsLetterNumberStr,bibleLexicon)

    versesHtml = [strongOccurrenceExamples(level,strongsLetterNumberStr,state)]

    pageHtml = f'''{top}
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><a href="../HebWrd/index.htm#Top">Hebrew words index</a> <a href="../HebWrd/transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><a href="../HebLem/index.htm#Top">Hebrew lemmas index</a> <a href="../HebLem/transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><a href="../HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="../GrkWrd/index.htm#Top">Greek words index</a> <a href="../GrkWrd/transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><a href="../GrkLem/index.htm#Top">Greek lemmas index</a> <a href="../GrkLem/transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><a href="../GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="../Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <a href="../Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <a href="../Per/index.htm#Top">All people index</a> <a href="../Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="../Stats/index.htm#Top">Bible statistics index</a></p>
<h1 id="Top">Strong\'s {strongsLetterNumberStr}</h1>
<p class="pgNav">{prevLink}<b>{strongsLetterNumberStr}</b> <a title="Go to Greek Strong\'s index" href="index.htm">⌂</a>{nextLink}</p>
<p class="btnBar"><button type="button" id="wordsButton" title="Hide/Show verse refs" onclick="hide_show_words()">Hide verse refs</button> <button type="button" id="versesButton" title="Hide/Show verse lines" onclick="hide_show_verses()">Hide verses</button> <button type="button" id="coloursButton" title="Hide/Show verse colours" onclick="hide_show_colours()">Hide verse colours</button></p>
<p>{middle}</p>{lexicalResourceLinks(level,'Grk',state,strong=strongsLetterNumberStr)}{''.join(versesHtml)}
<p>View on <a href="https://BibleHub.com/greek/{strongsNumber}.htm">BibleHub</a>.</p>
{makeBottom( level, None, 'StrongsPage' )}'''
    pageHtml = mapHtmlLinks(pageHtml, 'OET-LV', level, state, segmentType='reference')
    assert checkHtml( 'StrongsPage', pageHtml )
    with open( filepath, 'wt', encoding='utf-8' ) as html_output_file:
        html_output_file.write( pageHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  Wrote {len(pageHtml):,} characters to {output_filename}" )

    return True, indexEntryHtml
# end of createOETReferencePages.create_Greek_Strongs_page

def _create_Greek_Strongs_page_MP( parameters ):
    """
    Multiprocessing version! (forked children inherit our module-level state copy-on-write)

    Parameter is a 5-tuple containing the parameters (WITHOUT state or bibleLexicon -- use the inherited ones).
    Returns the (result,indexEntryHtml) 2-tuple from create_Greek_Strongs_page because changes that a
        child process makes to the inherited state are lost on exit.
    """
    # fnPrint( DEBUGGING_THIS_MODULE, f"_create_Greek_Strongs_page_MP( {parameters} )" )
    return create_Greek_Strongs_page( *parameters, _strongsPageBibleLexicon, state )
# end of ESFMBible._create_Greek_Strongs_page_MP

def create_Greek_Strongs_pages( level:int, outputFolderPath:Path, bibleLexicon:BibleLexicon, state:State ) -> int:
    """
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  Making Greek Strong's pages…" )

    try: os.makedirs( outputFolderPath )
    except FileExistsError: pass # it was already there

    prepareStrongOccurrences(state) # Prepare once before forking page workers.
    indexList = []
    finalStrongsNumber = 5624
    # indexDistance = finalStrongsNumber // NUM_STRONGS_INDEX_ENTRIES
    # print( f"  Greek: {finalStrongsNumber=} {NUM_STRONGS_INDEX_ENTRIES=} {indexDistance=}" )
    indexDistance = 100 # was 94
    numPagesMade = 0
    global _strongsPageBibleLexicon
    _strongsPageBibleLexicon = bibleLexicon # Make it available to our forked children (see wrapper above)
    if BibleOrgSysGlobals.maxProcesses > 1 \
    and not BibleOrgSysGlobals.alreadyMultiprocessing: # Process all the Strong's pages with different processes
        # NOTE: We use an explicit 'fork' context because Python 3.14 changed the default start method
        #        to 'forkserver' which would NOT inherit our huge module-level state (12 GiB of Bibles).
        #        Forked children share that memory copy-on-write, so this costs almost nothing extra.
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  Creating{'' if not state.TEST_MODE_FLAG or state.ALL_TEST_REFERENCE_PAGES_FLAG else ' up to'} {finalStrongsNumber:,} Greek Strong's pages using {BibleOrgSysGlobals.maxProcesses} forked processes…" )
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, "    NOTE: Outputs (including error and warning messages) from various words may be interspersed." )

        parameters, taskMetaList = [], []
        for strongsNumber in range( 1, finalStrongsNumber+1 ):
            if state.TEST_MODE_FLAG and not state.ALL_TEST_REFERENCE_PAGES_FLAG:
                if strongsNumber not in state.OETRefData['usedGrkStrongs']:
                    # print( f"Skipping {strongsLetterNumberString} because not in {list(state.OETRefData['usedGrkStrongs'])[:20]}")
                    continue
            parameters.append( (level, strongsNumber, finalStrongsNumber, indexDistance, outputFolderPath) )
            taskMetaList.append( strongsNumber )
        assert len(parameters) == len(taskMetaList)
        results = runParallelPages(_create_Greek_Strongs_page_MP, parameters,
            taskNames=[str(p[1]) for p in parameters])
        assert len(results) == len(parameters)
        for (result,indexEntryHtml),_unusedStrongNumber in zip( results, taskMetaList ):
            if result: numPagesMade += 1
            if indexEntryHtml is not None: indexList.append( indexEntryHtml )
    else: # no multi-processing
        for strongsNumber in range( 1, finalStrongsNumber+1 ):
            if state.TEST_MODE_FLAG and not state.ALL_TEST_REFERENCE_PAGES_FLAG:
                if strongsNumber not in state.OETRefData['usedGrkStrongs']:
                    # print( f"Skipping {strongsLetterNumberString} because not in {list(state.OETRefData['usedGrkStrongs'])[:20]}")
                    continue
            result,indexEntryHtml = create_Greek_Strongs_page( level, strongsNumber, finalStrongsNumber, indexDistance, outputFolderPath, bibleLexicon, state )
            if result: numPagesMade += 1
            if indexEntryHtml is not None: indexList.append( indexEntryHtml )

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    Made {numPagesMade:,} {f'out of {finalStrongsNumber:,} ' if numPagesMade<finalStrongsNumber else ''}Greek Strong's pages." )

    # Create index page for this Strong's folder
    filename = 'index.htm'
    filepath = outputFolderPath.joinpath( filename )
    top = makeTop(level, None, 'StrongsIndex', None, state, metadata=(
        'Strong’s Greek lexicon — number index',
        f'Browse the {len(indexList):,} indexed Strong’s numbers with their Greek spellings and transliterations.'))
    indexHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><a href="../HebWrd/index.htm#Top">Hebrew words index</a> <a href="../HebWrd/transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><a href="../HebLem/index.htm#Top">Hebrew lemmas index</a> <a href="../HebLem/transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><a href="../HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="../GrkWrd/index.htm#Top">Greek words index</a> <a href="../GrkWrd/transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><a href="../GrkLem/index.htm#Top">Greek lemmas index</a> <a href="../GrkLem/transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><span class="selectedBook">Greek Strong\'s numbers index</span> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="../Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <a href="../Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <a href="../Per/index.htm#Top">All people index</a> <a href="../Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="../Stats/index.htm#Top">Bible statistics index</a></p>
<h1 id="Top">Strong\'s Greek Index ({len(indexList):,})</h1>
{filterableIndex(level,'<ul>'+NEWLINE.join(indexList)+'</ul>','li')}
{makeBottom( level, None, 'StrongsIndex' )}'''
    assert checkHtml( 'StrongsIndex', indexHtml )
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )

    try: del state.OETRefData['usedGrkStrongs']
    except KeyError: pass # ignore if it never existed
# end of createOETReferencePages.create_Greek_Strongs_pages function






def create_person_pages( level:int, outputFolderPath:Path, state:State ) -> int:
    """
    Make pages for all the words to link to.

    There's almost identical code in createOETReferencePages() in OpenBibleData createOETReferencePages.py (sadly)
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  Making person pages…" )

    try: os.makedirs( outputFolderPath )
    except FileExistsError: pass # it was already there

    entities = loadReferenceEntities(THEOGRAPHIC_INPUT_FOLDER_PATH,state)
    selectedReferences = defaultdict(list)
    for _name,personID,citations in IMPORTANT_PEOPLE_CHRONOLOGICAL_LIST:
        if personID: selectedReferences['P'+personID].extend(citations)

    with open( THEOGRAPHIC_INPUT_FOLDER_PATH.joinpath( 'normalised_People.json' ), 'rb' ) as people_file:
        peopleDict = json.load( people_file )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    Loaded {len(peopleDict):,} person entries." )

    # Firstly, make a list of all the keys
    peopleKeys = []
    for personKey in peopleDict:
        if personKey == '__HEADERS__': continue
        if personKey == '__COLUMN_HEADERS__': continue
        peopleKeys.append( personKey )

    # Now make a page for each person
    for n,personKey in enumerate( peopleKeys ):
        entry = peopleDict[personKey]
        previousLink = f'''<a title="Previous person" href="{peopleKeys[n-1][1:]}.htm#Top">←</a>''' if n else ''
        nextLink = f'''<a title="Next person" href="{peopleKeys[n+1][1:]}.htm#Top">→</a>''' if n+1<len(peopleKeys) else ''

        personName = entry['displayTitle']
        bornYear = f"{entry['birthYear']}" if entry['birthYear'] else ''
        diedYear = f"{entry['deathYear']}" if entry['deathYear'] else ''
        if bornYear.startswith('-'): bornYear = f'{bornYear[1:]} BC' # These are narrow spaces
        elif bornYear: bornYear = f'{bornYear} AD'
        if diedYear.startswith('-'): diedYear = f'{diedYear[1:]} BC'
        elif diedYear: diedYear = f'{diedYear} AD'
        bornStr = f' Born: {bornYear}' if bornYear else '' # These are em-spaces
        diedStr = f' Died: {diedYear}' if diedYear else ''

        articleHtml = livenMD(level, entry['dictText'],state,personKey)
        bodyHtml = f'''<h1 id="Top">{personName.replace( "'", '’' )}</h1>
<p class="personName">{articleHtml}</p>
<p class="personGender">{entry['gender']}{bornStr}{diedStr}</p>'''
        bodyHtml += entityRelationships(personKey,level,entities)
        bodyHtml += entityPassages(personKey,level,entities,state,selectedReferences.get(personKey,()))
        bodyHtml += entityTaggedWords(personKey,level,entities,state)
        bodyHtml += entityRelatedResources(personKey,level,state)

        # Now put it all together
        output_filename = f"{personKey[1:]}.htm"
        top = makeTop(level, None, 'person', None, state, metadata=entityMetadata('person', personKey, entry, entities, articleHtml))
        html = f'''{top}
<p class="prevNextLinks">{previousLink} <a title="Go to important people alphabetical index" href="importantPeopleAlphabeticalIndex.htm#Top">IA</a> <a title="Go to important people chronological index" href="importantPeopleChronologicalIndex.htm#Top">IC</a> <a title="Go to all people index" href="index.htm">⌂</a> {nextLink}</p>
{bodyHtml}
<p class="thanks"><small>Grateful thanks to <a href="https://Viz.Bible">Viz.Bible</a> for these links and this data.</small></p>
{makeBottom( level, None, 'person' )}'''
        filepath = outputFolderPath.joinpath( output_filename )
        assert not filepath.is_file() # Check that we're not overwriting anything
        with open( filepath, 'wt', encoding='utf-8' ) as html_output_file:
            html_output_file.write( html )
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
            vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  Wrote {len(html):,} characters to {output_filename}" )

    # Create index page for this folder
    personLinks = entityIndexLinks(peopleKeys,entities,state)
    filename = 'index.htm'
    filepath = outputFolderPath.joinpath( filename )
    top = makeTop(level, None, 'personIndex', None, state, metadata=(
        'People in the Bible — alphabetical index',
        'Find people by their traditional or OET names and follow links to their entries and recorded passages.'))
    indexHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><a href="../HebWrd/index.htm#Top">Hebrew words index</a> <a href="../HebWrd/transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><a href="../HebLem/index.htm#Top">Hebrew lemmas index</a> <a href="../HebLem/transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><a href="../HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="../GrkWrd/index.htm#Top">Greek words index</a> <a href="../GrkWrd/transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><a href="../GrkLem/index.htm#Top">Greek lemmas index</a> <a href="../GrkLem/transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><a href="../GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="../Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <a href="../Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <span class="selectedBook">All people index</span> <a href="../Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="../Stats/index.htm#Top">Bible statistics</a></p>
<h1 id="Top">All Bible People Index ({len(peopleKeys):,})</h1>
<p class="note">Find people by traditional or OET-RV name. Alternative names and spellings link to the same person; verse references distinguish namesakes.</p>
{filterableIndex(level,'<p>'+' '.join(personLinks)+'</p>')}
{makeBottom( level, None, 'personIndex' )}'''
    assert checkHtml( 'personIndex', indexHtml )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )
# end of createOETReferencePages.create_person_pages function


def create_important_person_pages( level:int, outputFolderPath:Path, state:State ) -> int:
    """
    Make a person page only listing important people like Adam, Abraham, ...

    This includes links to the person pages (made above)
        PLUS to the first appropriate OET sections
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  Making important person pages…" )

    try: os.makedirs( outputFolderPath )
    except FileExistsError: pass # it was already there

    # Firstly, make a list of all the Theographic keys
    with open( THEOGRAPHIC_INPUT_FOLDER_PATH.joinpath( 'normalised_People.json' ), 'rb' ) as people_file:
        peopleDict = json.load( people_file )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    Loaded {len(peopleDict):,} person entries." )
    peopleKeys = []
    for personKey in peopleDict:
        if personKey == '__HEADERS__': continue
        if personKey == '__COLUMN_HEADERS__': continue
        assert personKey[0] == 'P'
        peopleKeys.append( personKey[1:] )
        # print( f"{personKey[1:]=}")

    chronologicalPeople = _importantPeopleWithRVNames(IMPORTANT_PEOPLE_CHRONOLOGICAL_LIST,loadOETRVNameAliases(state))
    alphabeticalPeople = _importantPeopleAlphabeticalList(chronologicalPeople)

    # Now make the important people CHRONOLOGICAL list
    personLinksStrings = []
    for personNumber,(personNameBit, personRefName, personRefList) in enumerate(chronologicalPeople):
        personNameBit = escape(personNameBit)
        # print( f"      {level=} {personName=} {personRefName=} {personRef=}" )
        personPageLinkPart = None
        if personRefName in peopleKeys:
            personPageLinkPart = personRefName
        # else:
        #     if personNameBit == 'Abram': personPageLinkPart = 'Abraham'
        #     elif personNameBit in ('Malki-Tsedek/<small>Melchizedek</small>','Melchizedek/Malki-Tsedek'): personPageLinkPart = 'Melchisedec'
        #     if personNameBit in peopleKeys:
        #         personPageLinkPart = personNameBit
        #     elif '/' in personNameBit:
        #         name1, name2  = personNameBit.split( '/', 1 )
        #         if name1 in peopleKeys: personPageLinkPart = name1
        #         else:
        #             name2 = name2.replace( '<small>', '' ).replace( '</small>', '' )
        #             if name2 in peopleKeys: personPageLinkPart = name2
        personPageLink = f'<a title="Go to person details page" href="{personPageLinkPart}.htm"><b>{personNameBit}</b></a>' if personPageLinkPart else f'({personNameBit})'

        fullPersonLink = f'<h2 class="referenceEntryTitle">{personPageLink}</h2>'+selectedPassageControls(personRefList,level,state,f'person{personNumber}_')
        # print( f"        {fullPersonLink=}" )
        # personLinks.append( (personName,fullPersonLink) )
        personLinksStrings.append( f'<div>{fullPersonLink}</div>' )

    # Create this second index page for this folder (there's already one for ALL people)
    filename = 'importantPeopleChronologicalIndex.htm'
    filepath = outputFolderPath.joinpath( filename )
    top = makeTop(level, None, 'personIndex', None, state, metadata=(
        'Important Bible people — chronological index',
        'Follow selected Bible figures in chronological order, with links to their entries and passages.'))
    indexHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><a href="../HebWrd/index.htm#Top">Hebrew words index</a> <a href="../HebWrd/transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><a href="../HebLem/index.htm#Top">Hebrew lemmas index</a> <a href="../HebLem/transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><a href="../HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="../GrkWrd/index.htm#Top">Greek words index</a> <a href="../GrkWrd/transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><a href="../GrkLem/index.htm#Top">Greek lemmas index</a> <a href="../GrkLem/transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><a href="../GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="../Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <span class="selectedBook">Important people chronological index</span> <a href="../Per/index.htm#Top">All people index</a> <a href="../Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="../Stats/index.htm#Top">Bible statistics</a></p>
<h1 id="Top">Important Bible People Chronological Index ({len(IMPORTANT_PEOPLE_CHRONOLOGICAL_LIST):,})</h1>
<p class="note">One entry per character, in approximate narrative chronology. The historical placement of some people, including Job, Joel, and Obadiah, is uncertain. Characters in parables are labelled.</p>
{'\n'.join(personLinksStrings)}
{makeBottom( level, None, 'personIndex' )}'''
    assert checkHtml( 'personIndex', indexHtml )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )


    # Now make the important people ALPHABETICAL list
    personLinksString = ''
    letterLinks = {}
    for personNumber,(personNameBit, personRefName, personRefList) in enumerate(alphabeticalPeople):
        # print( f"      {level=} {personName=} {personRefName=} {personRef=}" )
        personPageLinkPart = None
        if personRefName in peopleKeys:
            personPageLinkPart = personRefName
        # else:
        #     if personNameBit == 'Abram': personPageLinkPart = 'Abraham'
        #     elif personNameBit in ('Malki-Tsedek/<small>Melchizedek</small>','Melchizedek/Malki-Tsedek'): personPageLinkPart = 'Melchisedec'
        #     if personNameBit in peopleKeys:
        #         personPageLinkPart = personNameBit
        #     elif '/' in personNameBit:
        #         name1, name2  = personNameBit.split( '/', 1 )
        #         if name1 in peopleKeys: personPageLinkPart = name1
        #         else:
        #             name2 = name2.replace( '<small>', '' ).replace( '</small>', '' )
        #             if name2 in peopleKeys: personPageLinkPart = name2
        personPageLink = f'<a title="Go to person details page" href="{personPageLinkPart}.htm"><b>{personNameBit}</b></a>' if personPageLinkPart else f'({personNameBit})'

        fullPersonLink = f'<h2 class="referenceEntryTitle">{personPageLink}</h2>'+selectedPassageControls(personRefList,level,state,f'person{personNumber}_')
        # print( f"        {fullPersonLink=}" )
        # personLinks.append( (personName,fullPersonLink) )
        letter = personNameBit[0].upper()
        letterId = ''
        if letter not in letterLinks:
            letterId = f' id="people-{letter}"'
            letterLinks[letter] = f'<a href="#people-{letter}" title="Names beginning with {letter}">{letter}</a>'
        personLinksString += f'<div{letterId}>{fullPersonLink}</div>'

    # Create this third index page for this folder (there's already one for ALL people)
    filename = 'importantPeopleAlphabeticalIndex.htm'
    filepath = outputFolderPath.joinpath( filename )
    top = makeTop(level, None, 'personIndex', None, state, metadata=(
        'Important Bible people — alphabetical index',
        'Look up selected Bible figures alphabetically by name and explore their entries and passages.'))
    indexHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><a href="../HebWrd/index.htm#Top">Hebrew words index</a> <a href="../HebWrd/transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><a href="../HebLem/index.htm#Top">Hebrew lemmas index</a> <a href="../HebLem/transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><a href="../HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="../GrkWrd/index.htm#Top">Greek words index</a> <a href="../GrkWrd/transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><a href="../GrkLem/index.htm#Top">Greek lemmas index</a> <a href="../GrkLem/transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><a href="../GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><span class="selectedBook">Important people alphabetical index</span> <a href="../Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <a href="../Per/index.htm#Top">All people index</a> <a href="../Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="../Stats/index.htm#Top">Bible statistics</a></p>
<h1 id="Top">Important Bible People Alphabetical Index ({len(IMPORTANT_PEOPLE_CHRONOLOGICAL_LIST):,})</h1>
<p class="note">{len(IMPORTANT_PEOPLE_CHRONOLOGICAL_LIST):,} distinct characters, listed under {len(alphabeticalPeople):,} names and alternative spellings, including OET-RV names. Alternative names link to the same person and selected passages. Characters in parables are labelled.</p>
<p class="alphabetIndex" role="navigation" aria-label="Jump to names by first letter">{' '.join(letterLinks.values())}</p>
<div>{personLinksString}</div>
{makeBottom( level, None, 'personIndex' )}'''
    assert checkHtml( 'personIndex', indexHtml )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )
# end of createOETReferencePages.create_important_person_pages function


def create_location_pages( level:int, outputFolderPath:Path, state:State ) -> int:
    """
    Make pages for all the words to link to.

    There's almost identical code in createOETReferencePages() in OpenBibleData createOETReferencePages.py (sadly)
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  Making location pages…" )

    try: os.makedirs( outputFolderPath )
    except FileExistsError: pass # it was already there

    entities = loadReferenceEntities(THEOGRAPHIC_INPUT_FOLDER_PATH,state)

    with open( THEOGRAPHIC_INPUT_FOLDER_PATH.joinpath( 'normalised_Places.json' ), 'rb' ) as locations_file:
        locationsDict = json.load( locations_file )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    Loaded {len(locationsDict):,} location entries." )

    # Firstly, make a list of all the keys
    placeKeys = []
    for placeKey in locationsDict:
        if placeKey == '__HEADERS__': continue
        if placeKey == '__COLUMN_HEADERS__': continue
        placeKeys.append( placeKey )

    # Now make a page for each location
    for n,placeKey in enumerate( placeKeys ):
        entry = locationsDict[placeKey]
        previousLink = f'''<a title="Previous location" href="{placeKeys[n-1][1:]}.htm#Top">←</a>''' if n else ''
        nextLink = f'''<a title="Next location" href="{placeKeys[n+1][1:]}.htm#Top">→</a>''' if n+1<len(placeKeys) else ''

        placeName = entry['displayTitle']
        commentStr = f" {entry['comment']}" if entry['comment'] else ''

        adjustedArticleText = entry['dictText'].replace( 'Authorized Version', 'King James Bible' )
        locationVersions = f'''<p class="locationVersions">KJB,ESV = ‘{entry['kjvName']}’</p>''' \
                        if entry['kjvName']==entry['esvName'] else \
                       f'''<p class="locationVersions">KJB=‘{entry['kjvName']}’ ESV=‘{entry['esvName']}’</p>'''

        articleHtml = livenMD(level, adjustedArticleText,state,placeKey)
        bodyHtml = f'''<h1 id="Top">{placeName.replace( "'", '’' )}</h1>
<p class="locationName">{articleHtml}</p>
<p class="locationType">{entry['featureType']}{f"/{entry['featureSubType']}" if entry['featureSubType'] else ''}{f' {commentStr}' if commentStr else ''}</p>
{locationVersions}'''
        bodyHtml += entityRelationships(placeKey,level,entities)
        bodyHtml += entityPassages(placeKey,level,entities,state)
        bodyHtml += entityTaggedWords(placeKey,level,entities,state)
        bodyHtml += entityRelatedResources(placeKey,level,state)

        # Now put it all together
        output_filename = f"{placeKey[1:]}.htm"
        top = makeTop(level, None, 'location', None, state, metadata=entityMetadata('place', placeKey, entry, entities, articleHtml))
        html = f'''{top}
<p class="prevNextLinks">{previousLink} <a title="Go to locations index" href="index.htm">⌂</a> {nextLink}</p>
{bodyHtml}
<p class="thanks"><small>Grateful thanks to <a href="https://Viz.Bible">Viz.Bible</a> for these links and this data.</small></p>
{makeBottom( level, None, 'location' )}'''
        filepath = outputFolderPath.joinpath( output_filename )
        assert not filepath.is_file() # Check that we're not overwriting anything
        with open( filepath, 'wt', encoding='utf-8' ) as html_output_file:
            html_output_file.write( html )
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
            vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  Wrote {len(html):,} characters to {output_filename}" )

    # Create index page for this folder
    locationLinks = entityIndexLinks(placeKeys,entities,state)
    filename = 'index.htm'
    filepath = outputFolderPath.joinpath( filename )
    top = makeTop(level, None, 'locationIndex', None, state, metadata=(
        'Places in the Bible — alphabetical index',
        'Find biblical locations by traditional or OET name and open the entry for each place.'))
    indexHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><a href="../HebWrd/index.htm#Top">Hebrew words index</a> <a href="../HebWrd/transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><a href="../HebLem/index.htm#Top">Hebrew lemmas index</a> <a href="../HebLem/transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><a href="../HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="../GrkWrd/index.htm#Top">Greek words index</a> <a href="../GrkWrd/transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><a href="../GrkLem/index.htm#Top">Greek lemmas index</a> <a href="../GrkLem/transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><a href="../GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="../Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <a href="../Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <a href="../Per/index.htm#Top">All people index</a> <span class="selectedBook">Locations index</span></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="../Stats/index.htm#Top">Bible statistics</a></p>
<h1 id="Top">Bible Locations Index ({len(placeKeys):,})</h1>
<p class="note">Find places by traditional or OET-RV name. Alternative names and spellings link to the same place; verse references distinguish namesakes.</p>
{filterableIndex(level,'<p>'+' '.join(locationLinks)+'</p>')}
{makeBottom( level, None, 'locationIndex' )}'''
    assert checkHtml( 'locationIndex', indexHtml )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )
# end of createOETReferencePages.create_location_pages function


def create_statistics_pages( level:int, outputFolderPath:Path, state:State ) -> int:
    """
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  Making statistics pages…" )

    try: os.makedirs( outputFolderPath )
    except FileExistsError: pass # it was already there

    bvs = BibleVersificationSystem( 'BibMaxRef' )

    # Create chapters page
    output_filename = 'Chapters.htm'
    filepath = outputFolderPath.joinpath( output_filename )
    top = makeTop(level, None, 'statistics', None, state, metadata=(
        'Bible chapter and verse counts — Western Protestant canon',
        'Compare chapter and verse counts by book in the traditional Western Protestant Bible.'))
    # Do it three times to get the right order for us: OT, DC, NT
    chaptersData5columns = [(BBB, getOETBookName(BBB),'OT',bvs.getNumChapters(BBB),bvs.getTotalNumVerses(BBB))
                        for BBB in bvs if bos_books_codes_py.is_old_testament_nr(BBB)]
    chaptersData5columns += [(BBB, getOETBookName(BBB),'DC',bvs.getNumChapters(BBB),bvs.getTotalNumVerses(BBB))
                        for BBB in bvs if bos_books_codes_py.is_deuterocanon_nr(BBB)]
    chaptersData5columns += [(BBB, getOETBookName(BBB),'NT',bvs.getNumChapters(BBB),bvs.getTotalNumVerses(BBB))
                        for BBB in bvs if bos_books_codes_py.is_new_testament_nr(BBB)]
    # print( f"({len(chaptersData5columns)}) {chaptersData5columns=}" )
    totalChapters = total66Chapters = totalOTChapters = totalDCChapters = totalNTChapters = 0
    totalVerses = total66Verses = totalOTVerses = totalDCVerses = totalNTVerses = 0
    for BBB,_bkName,_testamentAbbrev,numChaps,numVerses in chaptersData5columns:
        if bos_books_codes_py.is_old_testament_nr(BBB):
            totalOTChapters += numChaps; totalOTVerses += numVerses
            total66Chapters += numChaps; total66Verses += numVerses
            totalChapters += numChaps; totalVerses += numVerses
        elif bos_books_codes_py.is_deuterocanon_nr(BBB):
            totalDCChapters += numChaps; totalDCVerses += numVerses
            totalChapters += numChaps; totalVerses += numVerses
        elif bos_books_codes_py.is_new_testament_nr(BBB):
            totalNTChapters += numChaps; totalNTVerses += numVerses
            total66Chapters += numChaps; total66Verses += numVerses
            totalChapters += numChaps; totalVerses += numVerses
    # print( f"    {totalOTChapters=} {totalDCChapters=} {totalNTChapters=} {total66Chapters=}" )
    # print( f"    {totalOTVerses=} {totalDCVerses=} {totalNTVerses=} {total66Verses=}" )
    # Add percentage columns ready for sorting
    chaptersData8columns = []
    for BBB,bkName,testamentAbbrev,numChaps,numVerses in chaptersData5columns:
            verseTotalPercent66 = f'{numVerses*100/total66Verses:0.1f}'
            verseTotalPercent = f'{numVerses*100/totalVerses:0.1f}'
            verseTestamentPercent = f'''{numVerses*100/(totalOTVerses if testamentAbbrev=='OT' else totalNTVerses if testamentAbbrev=='NT' else totalDCVerses):0.1f}'''
            chaptersData8columns.append( (BBB,bkName,testamentAbbrev,numChaps,numVerses,verseTotalPercent66,verseTotalPercent,verseTestamentPercent) )
    # print( f"({len(chaptersData8columns)}) {chaptersData8columns=}" )

    chapters66HtmlTableLines = []
    for BBB,bkName,testamentAbbrev,numChaps,numVerses,verseTotalPercent66,verseTotalPercent,verseTestamentPercent in chaptersData8columns:
        if bos_books_codes_py.is_old_testament_nr(BBB) or bos_books_codes_py.is_new_testament_nr(BBB):
            chapters66HtmlTableLines.append( f'''<tr><td style="text-align:center;">{len(chapters66HtmlTableLines)+1}</td><td>{BBB}</td><td style="text-align:center;">{statisticsBookLink(level,BBB,bkName,state)}</td><td style="text-align:right;">{numChaps}</td><td style="text-align:right;">{numVerses:,}</td><td style="text-align:right;">{verseTotalPercent66}%</td><td style="text-align:right;">{verseTestamentPercent}% {testamentAbbrev}</td></tr>''' )
    # print( f"({len(chapters66HtmlTableLines)}) {chapters66HtmlTableLines=}" )
    chapters66Html = f'''<table style="width:95%;">
<tr><th>Number</th><th>Code</th><th>Book name</th><th>Chapters</th><th>Verses</th><th>Bible</th><th>Testament</th></tr>
{NEWLINE.join( chapters66HtmlTableLines )}
<tr><td></td><td></td><td style="text-align:center;"><b>TOTAL</b></td><td style="text-align:right;"><b>{total66Chapters:,}</b></td><td style="text-align:right;"><b>{total66Verses:,}</b></td><td></td><td></td></tr>
</table>'''

    chaptersHtmlTableLines = []
    for BBB,bkName,testamentAbbrev,numChaps,numVerses,verseTotalPercent66,verseTotalPercent,verseTestamentPercent in chaptersData8columns:
        if bos_books_codes_py.is_old_testament_nr(BBB) or bos_books_codes_py.is_deuterocanon_nr(BBB) or bos_books_codes_py.is_new_testament_nr(BBB):
            chaptersHtmlTableLines.append( f'''<tr><td style="text-align:center;">{len(chaptersHtmlTableLines)+1}</td><td>{BBB}</td><td style="text-align:center;">{statisticsBookLink(level,BBB,bkName,state)}</td><td style="text-align:right;">{numChaps}</td><td style="text-align:right;">{numVerses:,}</td><td style="text-align:right;">{verseTotalPercent}%</td><td style="text-align:right;">{verseTestamentPercent}% {testamentAbbrev}</td></tr>''' )
    # print( f"({len(chaptersHtmlTableLines)}) {chaptersHtmlTableLines=}" )
    chaptersHtml = f'''<table style="width:95%;">
<tr><th>Number</th><th>Code</th><th>Book name</th><th>Chapters</th><th>Verses</th><th>Bible</th><th>Testament</th></tr>
{NEWLINE.join( chaptersHtmlTableLines )}
<tr><td></td><td></td><td style="text-align:center;"><b>TOTAL</b></td><td style="text-align:right;"><b>{totalChapters:,}</b></td><td style="text-align:right;"><b>{totalVerses:,}</b></td><td></td><td></td></tr>
</table>'''

    chaptersData8columns.sort(key=lambda x:x[4], reverse=False) # Sort in place
    sortedChapters66HtmlTableLines = []
    for BBB,bkName,testamentAbbrev,numChaps,numVerses,verseTotalPercent66,verseTotalPercent,verseTestamentPercent in chaptersData8columns:
        if bos_books_codes_py.is_old_testament_nr(BBB) or bos_books_codes_py.is_new_testament_nr(BBB):
            sortedChapters66HtmlTableLines.append( f'''<tr><td style="text-align:center;">{len(sortedChapters66HtmlTableLines)+1}</td><td>{BBB}</td><td style="text-align:center;">{statisticsBookLink(level,BBB,bkName,state)}</td><td style="text-align:right;">{numChaps}</td><td style="text-align:right;">{numVerses:,}</td><td style="text-align:right;">{verseTotalPercent66}%</td><td style="text-align:right;">{verseTestamentPercent}% {testamentAbbrev}</td></tr>''' )
    # print( f"({len(chapters66HtmlTableLines)}) {chapters66HtmlTableLines=}" )
    sortedChapters66Html = f'''<table style="width:95%;">
<tr><th>Number</th><th>Code</th><th>Book name</th><th>Chapters</th><th>Verses</th><th>Bible</th><th>Testament</th></tr>
{NEWLINE.join( sortedChapters66HtmlTableLines )}
<tr><td></td><td></td><td style="text-align:center;"><b>TOTAL</b></td><td style="text-align:right;"><b>{total66Chapters:,}</b></td><td style="text-align:right;"><b>{total66Verses:,}</b></td><td></td><td></td></tr>
</table>'''

    sortedChaptersHtmlTableLines = []
    for BBB,bkName,testamentAbbrev,numChaps,numVerses,verseTotalPercent66,verseTotalPercent,verseTestamentPercent in chaptersData8columns:
        if bos_books_codes_py.is_old_testament_nr(BBB) or bos_books_codes_py.is_deuterocanon_nr(BBB) or bos_books_codes_py.is_new_testament_nr(BBB):
            sortedChaptersHtmlTableLines.append( f'''<tr><td style="text-align:center;">{len(sortedChaptersHtmlTableLines)+1}</td><td>{BBB}</td><td style="text-align:center;">{statisticsBookLink(level,BBB,bkName,state)}</td><td style="text-align:right;">{numChaps}</td><td style="text-align:right;">{numVerses:,}</td><td style="text-align:right;">{verseTotalPercent}%</td><td style="text-align:right;">{verseTestamentPercent}% {testamentAbbrev}</td></tr>''' )
    # print( f"({len(chaptersHtmlTableLines)}) {chaptersHtmlTableLines=}" )
    sortedChaptersHtml = f'''<table style="width:95%;">
<tr><th>Number</th><th>Code</th><th>Book name</th><th>Chapters</th><th>Verses</th><th>Bible</th><th>Testament</th></tr>
{NEWLINE.join( sortedChaptersHtmlTableLines )}
<tr><td></td><td></td><td style="text-align:center;"><b>TOTAL</b></td><td style="text-align:right;"><b>{totalChapters:,}</b></td><td style="text-align:right;"><b>{totalVerses:,}</b></td><td></td><td></td></tr>
</table>'''

    pageHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><a href="../HebWrd/index.htm#Top">Hebrew words index</a> <a href="../HebWrd/transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><a href="../HebLem/index.htm#Top">Hebrew lemmas index</a> <a href="../HebLem/transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><a href="../HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="../GrkWrd/index.htm#Top">Greek words index</a> <a href="../GrkWrd/transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><a href="../GrkLem/index.htm#Top">Greek lemmas index</a> <a href="../GrkLem/transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><a href="../GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="../Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <a href="../Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <a href="../Per/index.htm#Top">All people index</a> <a href="../Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><a href="../Stats/index.htm#Top">Bible statistics index</a></p>
<h1 id="Top">Bible Chapters and Verses—Traditional Western Protestant</h1>
{chapters66Html}
<h1>Bible Chapters and Verses—Traditional Western Protestant</h1>
<h2>Sorted by number of verses</h2>
{sortedChapters66Html}
<hr>
<h1>Bible Chapters and Verses—With Deuterocanon/Apocrypha</h1>
{chaptersHtml}
<h1>Bible Chapters and Verses—With Deuterocanon/Apocrypha</h1>
<h2>Sorted by number of verses</h2>
{sortedChaptersHtml}
{makeBottom( level, None, 'statisticsIndex' )}'''
    assert checkHtml( 'statisticsIndex', pageHtml )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as html_output_file:
        html_output_file.write( pageHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  Wrote {len(pageHtml):,} characters to {output_filename}" )

    # Create index page for this folder
    filename = 'index.htm'
    filepath = outputFolderPath.joinpath( filename )
    top = makeTop(level, None, 'statisticsIndex', None, state, metadata=(
        'Bible statistics — chapter and verse indexes',
        'Explore counts of Bible books, chapters and verses in the Open Bible Data statistics tables.'))
    indexHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<p class="note"><b><a href="../index.htm#Top">Reference lists contents page</a></b></p>
<p class="note"><a href="../HebWrd/index.htm#Top">Hebrew words index</a> <a href="../HebWrd/transIndex.htm#Top">Transliterated Hebrew words index</a></p>
<p class="note"><a href="../HebLem/index.htm#Top">Hebrew lemmas index</a> <a href="../HebLem/transIndex.htm#Top">Transliterated Hebrew lemmas index</a></p>
<p class="note"><a href="../HebStrng/index.htm#Top">Hebrew Strong\'s numbers index</a> <a href="../UHG/index.htm#Top">Hebrew grammar index</a></p>
<p class="note"><a href="../GrkWrd/index.htm#Top">Greek words index</a> <a href="../GrkWrd/transIndex.htm#Top">Transliterated Greek words index</a></p>
<p class="note"><a href="../GrkLem/index.htm#Top">Greek lemmas index</a> <a href="../GrkLem/transIndex.htm#Top">Transliterated Greek lemmas index</a></p>
<p class="note"><a href="../GrkStrng/index.htm#Top">Greek Strong\'s numbers index</a> <a href="../UGG/index.htm#Top">Greek grammar index</a></p>
<p class="note"><a href="../Per/importantPeopleAlphabeticalIndex.htm#Top">Important people alphabetical index</a> <a href="../Per/importantPeopleChronologicalIndex.htm#Top">Important people chronological index</a> <a href="../Per/index.htm#Top">All people index</a> <a href="../Loc/index.htm#Top">Locations index</a></p>
<p class="note"><a href="../Kingdoms/index.htm#Top">Promised land kingdoms index</a></p>
<p class="note"><span class="selectedBook">Bible statistics index</span></p>
<h1 id="Top">Bible Statistics Index</h1>
<p class="note"><a href="Chapters.htm">Bible chapters and verses</a></p>
{makeBottom( level, None, 'statisticsIndex' )}'''
    assert checkHtml( 'statisticsIndex', indexHtml )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )
# end of createOETReferencePages.create_statistics_pages function


mdLinkRegex = re.compile( '\\[(.+?)\\]\\((.+?)\\)' )
def livenMD( level:int, mdText:str, state=None, sourceName='' ) -> str:
    """
    Take markdown style links like '[Gen. 35:16](/gen#Gen.35.16)'
        from person and location pages
        and convert them to HTML links.
    """
    if BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 5: fnPrint( DEBUGGING_THIS_MODULE, f"livenMD( {level}, {mdText[:140]}… )" )

    # Firstly, try to improve the overall formatting
    mdText = mdText.replace( '\n\n', '</p><p class="markdown">' ).replace( '\n', '<br>' )
    mdText = mdText.replace( "'", '’' ) # Improve apostrophes

    # Now liven links
    count = 0
    searchStartIndex = 0
    while True: # Look for links that we could maybe liven
        match = mdLinkRegex.search( mdText, searchStartIndex )
        if not match:
            break
        if BibleOrgSysGlobals.verbosityLevel >= 4: dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  {match=} {match.groups()=}" )
        readableRef, mdLinkTarget = match.group(1), match.group(2)
        mdLinkTarget = mdLinkTarget.split( '#', 1 )[1]
        if mdLinkTarget.count( '.' ) == 2: # Then it's almost certainly an OSIS B/C/V ref
            OSISBkCode, C, V = mdLinkTarget.split( '.' )
            BBB = bos_books_codes_py.osis_book_code_to_bos_book_code( OSISBkCode )
            ourLinkTarget = f"{'../'*level}OET/byC/{BBB}_C{C}.htm#C{C}V{V}"
        else:
            assert mdLinkTarget.count( '.' ) == 1 # Then it's almost certainly an OSIS B/C ref
            OSISBkCode, C = mdLinkTarget.split( '.' )
            BBB = bos_books_codes_py.osis_book_code_to_bos_book_code( OSISBkCode )
            ourLinkTarget = referenceHref(level, (BBB, C, '1'), 'OET')
        # Validate source citations even when building without loaded passages.
        try: references = parseReferenceSelection(BBB,f'{C}:{V}' if mdLinkTarget.count('.')==2 else C,'eng')
        except (ValueError,KeyError) as error:
            logging.warning('Entity %s: cannot link article citation %r (%s): %s',sourceName,readableRef,mdLinkTarget,error)
            ourLink = readableRef
        else:
            ourLink = (referenceCitationLink(level,references[0],'eng','OET',readableRef,state) if state is not None
                       else f'<a title="View OET reference" href="{ourLinkTarget}">{readableRef}</a>')
        mdText = f'''{mdText[:match.start()]}{ourLink}{mdText[match.end():]}'''
        searchStartIndex = match.start() + len(ourLink)
        count += 1
    return mdText
# end of createOETReferencePages.livenMD function


def removeHebrewVowelPointing( text:str ) -> str:
    """
    Return the text with vowel pointing removed.
    """
    return removeHebrewOtherMarks( _removeHebrewVowelPointing( text, removeMetegOrSiluq=True ), removeSinShinDots=False )
# end of apply_Clear_Macula_OT_glosses.removeHebrewVowelPointing



def briefDemo() -> None:
    """
    Main program to handle command line parameters and then run what they want.
    """
    BibleOrgSysGlobals.introduceProgram( __name__, PROGRAM_NAME_VERSION, LAST_MODIFIED_DATE )

    # Demo the createOETReferencePages object
    pass
# end of createOETReferencePages.briefDemo

def fullDemo() -> None:
    """
    Full demo to check class is working
    """
    BibleOrgSysGlobals.introduceProgram( __name__, PROGRAM_NAME_VERSION, LAST_MODIFIED_DATE )

    # Demo the createOETReferencePages object
    pass
# end of createOETReferencePages.fullDemo

if __name__ == '__main__':
    from multiprocessing import freeze_support
    freeze_support() # Multiprocessing support for frozen Windows executables

    # Configure basic Bible Organisational System (BOS) set-up
    parser = BibleOrgSysGlobals.setup( SHORT_PROGRAM_NAME, PROGRAM_VERSION, LAST_MODIFIED_DATE )
    BibleOrgSysGlobals.addStandardOptionsAndProcess( parser )

    fullDemo()

    BibleOrgSysGlobals.closedown( PROGRAM_NAME, PROGRAM_VERSION )
# end of createOETReferencePages.py
