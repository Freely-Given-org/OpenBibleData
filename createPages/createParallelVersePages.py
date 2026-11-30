#!/usr/bin/env -S uv run
# -\*- coding: utf-8 -\*-
# SPDX-FileCopyrightText: © 2023 Robert Hunt <Freely.Given.org+OBD@gmail.com>
# SPDX-License-Identifier: CC0-1.0
#
# createParallelVersePages.py
#
# Module handling OpenBibleData createParallelVersePages functions
#
# Copyright (C) 2023-2026 Robert Hunt
# Author: Robert Hunt <Freely.Given.org+OBD@gmail.com>
# This source code is marked with CC0 1.0 Universal.
#    To view a copy of this license, visit http://creativecommons.org

"""
Module handling createParallelVersePages functions.

createParallelVersePages( level:int, folder:Path, state:State ) -> bool
createParallelVersePagesForBook( level:int, folder:Path, BBB:str, BBBLinks:list[str], state:State ) -> bool
getPlainText( givenVerseEntryList ) -> str
    Takes a verseEntryList and converts it to a string of plain text words.
    Used to compare critical Greek versions.
brightenSRGNT( BBB:str, C:str, V:str, brightenTextHtml:str, verseEntryList, state:State ) -> tuple[str,list[str]]
    Take the SR-GNT text (which includes punctuation and might also include <br> characters)
        and mark the role participants
brightenUHB( BBB:str, C:str, V:str, brightenUHBTextHtml:str, verseEntryList, state:State ) -> tuple[str,list[str]]
    Take the UHB text (which includes punctuation and might also include <br> characters)
        and mark the role participants
briefDemo() -> None
fullDemo() -> None
main calls fullDemo()


CHANGELOG:
    2023-10-23 Move SR-GNT up so it's under OET-LV
    2023-10-25 Add word numbers to SR-GNT words
    2023-12-15 Improve SR-GNT colorisation and add colourisation for other GNTs that differ
    2023-12-16 Fix bad links to version that don't have their own pages
    2024-01-08 Place UHB up higher on parallel pages
    2024-02-01 Add hide fields button
    2024-02-05 Add hide colours button
    2024-02-18 Add hide transliterations button
    2024-02-19 Add verse selection bar
    2024-04-30 In state.TEST_MODE_FLAG, only make parallel verse pages for the actual state.TEST_BOOK_LIST
    2024-06-05 Allow footnotes (but not cross-references) on these pages
    2024-06-25 Started work on adding maps from BibleMapper.com
    2024-09-20 Split out language data tables
    2024-09-23 Link to actual verse in version chapter pages (rather than #Top)
    2024-11-18 Use colour hilight on (apparent) word changes between KJB-1611 and 1769
    2025-01-13 Add multiprocessing
    2025-02-02 Added ID to clinksPar, make OET/OET-RV go to section instead of chapter
    2025-02-03 Chapter selector now goes to verse selector (#vsLst) not #Top
    2025-02-25 Improved colouring for changes between KJB-1611 and KJB-1769
    2025-03-14 Tried to improve that colouring so it highlights the FIRST different word, even if it's small like 'a'
    2025-04-02 Add English spell checks in TEST MODE
    2025-05-23 Added link to Scriptura Psalms Layer-by-Layer
    2025-07-05 Added link to Hebrew Phrasing pages for OT verses
    2025-07-12 Spell-check translated Luth and ClVg footnotes
    2025-09-02 Added RP (Byz) GNT
    2025-09-04 Highlighted first GNT word that differs from the SR-GNT
    2025-09-05 Record possible unmatched proper names
    2025-09-26 Added MSB (with comparison to BSB)
    2025-12-15 Get parallel book header line displaying all available books (not just OET-RV ones), grey out currently selected book
    2026-01-10 Add OET logo
    2026-02-05 Fixing OET-LV missing verses link
    2026-03-27 Added SIL Open Translator’s Notes
    2026-04-13 Add 'OET' id tag (as well as existing 'OET-RV' id tag)
    2026-05-26 Reducing some logging verbosity
    2026-07-05 Added OpenBibleImages
    2026-08-16 If second paired version is the same as the first, combine them (BSB/MSB & WEBBE/WMBB)
    2026-08-22 Import convertVerseEntryListToHtml directly from openbibledata_rust (convert.py deleted)
                which includes moving transliteration spans to be placed BEFORE any footnotes
    2026-08-24 Use multiprocessing for creating the per-book parallel verse pages
                (children return their collected versesWithImages, possibleUnmatchedProperNames,
                    and spell-check results for merging back into the parent state)
                NOTE: The printed spell-check summary can differ very slightly from sequential builds
                    because the shared word-set warming in spellCheckAndMarkHTMLText is order-dependent -- page output is unaffected
    2026-08-25 The OETHandlers functions are now imported from the Rust openbibledata_rust module (the Python OETHandlers.py was deleted).
    2026-08-27 Pre-load spell-check dictionaries/names in parent before forking so children don't redundantly reload them per book.
    2026-09-01 Fixed bad links on the second book index page
    2026-09-04 Don't display PARALLEL_VERSE_PAGE_SINGLE_VERSE_HTML_TEXT etc. if we're displaying the book intro rather than an actual verse
    2026-09-09 removeVersePunctuationForComparison and removeGreekPunctuation now call the Rust openbibledata_rust ports
    2026-09-15 ESFM word-link livening is now fused (single-pass) into openbibledata_rust.convertVerseEntryListToHtml via its new livenWordLinks kwarg, so the old livenOETWordLinks/livenOETCompatibleBereanWordLinks calls in the parallel-verse hot path have been removed.
    2026-09-17 Pre-load the sentenceImportance table in the parent before forking so the
                forked per-book workers inherit it copy-on-write and it's loaded/reported once
                (instead of once per worker).
    2026-10-12 Use BOS versification mappings for all parallel sources, with English navigation.
    2026-10-15 Hide complete secondary lines, including their parentheses and line breaks.
    2026-10-16 Report worker failures promptly via BOS, including abnormal process exits.
    2026-10-16 Import German and Latin translations from their separate BOS modules.
    2026-10-17 Log SR-GNT word-number mismatches as ERROR instead of CRITICAL.
    2026-10-17 Preserve Jubilee when applying the J-to-Y convention to modernised English.
    2026-10-17 Report books omitted from navigation and skip them before creating folders.
    2026-10-21 Share version-level substituted pickles and merge forked workers' additions.
    2026-10-21 Include OET colours in Hebrew keys when UHB alignment fails; handle standalone paragraph markers.
    2026-10-23 Share grammatical colour-key definitions with word and lemma pages.
    2026-10-24 Keep traditional abbreviations alongside OET names for the selected book.
    2026-10-26 Include Psalm headings in verse/chapter navigation and selector lists.
    2026-10-26 Avoid duplicate newlines when introductions have no verse metadata/text.
    2026-10-26 Add explained pages for alternate verse addresses after all ordinary pages finish.
    2026-10-26 Pass the navigation profile when retrieving original-numbered verse metadata.
    2026-10-30 Link first-chapter pages back through the chapter and book introductions.
    2026-10-30 Navigate through every chapter introduction; hide unavailable verse-list/interlinear links.
    2026-10-30 Retain the previous-chapter last-verse shortcut alongside verse 1's intro link.
    2026-10-30 Preserve James in modernised name alternatives and KJB comparisons.
    2026-10-30 Add reference resources supported by entity tags and explicit topic selections.
    2026-10-31 Explain conservative draft grammatical colours for additional OET books.
    2026-11-01 Put the DC draft colour key immediately after the last coloured version.
    2026-11-01 Use the actual Hebrew accents filenames and numbered-book/Song anchors.
    2026-11-01 Pass the current reference to the common version and mode navigation.
    2026-11-01 Export displayed supplementary text and notes for native search.
    2026-11-01 Prefer available sections for version links beside verse text.
    2026-11-01 Omit Intro from chapter choices on the introduction page itself.
    2026-11-01 Use em spaces between verse choices, matching the chapter choices.
    2026-11-01 Omit the verse-choice row on book introductions.
    2026-11-02 Display Intro in introduction titles and index labels instead of chapter -1.
    2026-11-02 Put passage reference material below the original-language key; omit Greek/Hebrew editions from Latin LAO.
    2026-11-02 Open chapters at verse 1 except Psalms with verse-zero text; retain access to introductory notes.
    2026-11-03 Generate static chapter/verse navigation before writing each page.
    2026-11-05 Identify parallel translations pages and their book indexes in search metadata.
    2026-11-19 Add the UBS Hebrew Old Testament Text Project (HOTTP) notes to OT verse pages.
    2026-11-20 Show Ya’akov/(James) in chapter lists now that the OET abbreviation is Yak.
    2026-11-22 Drop the parentheses around traditional names in OET book-link hover titles.
    2026-11-27 Show any traditional book abbreviation in the headings and navigation bars, e.g., '2 KEF (2 PET)'.
"""
from pathlib import Path
import os
import logging
from parallel import runParallelPages
import re
from collections import defaultdict

import BibleOrgSys.BibleOrgSysGlobals as BibleOrgSysGlobals
from BibleOrgSys.BibleOrgSysGlobals import fnPrint, vPrint, dPrint, rreplace, BOOKLIST_66
import BibleOrgSys.Formats.ESFMBible as ESFMBible
from substitutedVersions import getSubstitutedText, prepareSubstitutedVersions, saveSubstitutedVersions
from bible_organisational_system import getSmallLeadingInt
import bos_books_codes_py

from bible_transliterations import transliterate_Hebrew, transliterate_Greek

from settings import State, state, CNTR_BOOK_ID_MAP, reorderBooksForOETVersions
from oetWords import matchedHebrewWordRows
from studyReferences import passageReferenceMaterial
from grammaticalColours import GREEK_CASE_CLASS_KEY_DICT, HEBREW_CASE_CLASS_KEY_DICT
from oetDeuterocanon import dcGrammaticalColourKey
from pageMetadata import studyIndexMetadata, verseStudyMetadata
from navigation import navigationBookList, verseNavigationFirstVerses, bookName
from alternateVersePages import createAlternateVersePages
from versification import (navigationVersification, parallelVersePassage,
                            versePortionHtml, MissingMappedBookError)
from BibleOrgSys.Reference.BibleVersificationMappings import VersificationMappingError
from Bibles import formatTyndaleBookIntro, formatUnfoldingWordTranslationNotes, formatTyndaleNotes, \
                    getBibleMapperMaps, getOpenBibleImages, getVerseMetaInfoHtml
from jsonResources import getFormattedSILOpenTranslationNotes
from ubsHOTTP import formatHOTTPNotes
from html import do_OET_RV_HTMLcustomisations, do_OET_LV_HTMLcustomisations, \
                    do_GHT_HTMLcustomisations, do_LSV_HTMLcustomisations, do_T4T_HTMLcustomisations, \
                    handleAndExtractFootnotes, convert_adds_to_italics, removeDuplicateFNids, \
                    makeTop, makeBottom, makeBookNavListParagraph, checkHtml
from bibleNavigation import addReferenceNavigation, preferredReadingHref
from createSectionPages import findSectionNumber
from createOETReferencePages import OSHB_ADJECTIVE_DICT, OSHB_PARTICLE_DICT, OSHB_NOUN_DICT, OSHB_PREPOSITION_DICT, OSHB_PRONOUN_DICT, OSHB_SUFFIX_DICT
from spellCheckEnglish import spellCheckAndMarkHTMLText, collectSpellCheckResults, mergeSpellCheckResults, \
                            load_dict_sources, load_OET_LV_names, load_OET_RV_names
from openbibledata_rust import convertVerseEntryListToHtml, getOETTidyBBB, getOETBookName, getHebrewWordpageFilename, getGreekWordpageFilename, removeVersePunctuationForComparison, removeGreekPunctuation, removeGreekAccents


LAST_MODIFIED_DATE = '2026-11-22'
SHORT_PROGRAM_NAME = "createParallelVersePages"
PROGRAM_NAME = "OpenBibleData createParallelVersePages functions"
PROGRAM_VERSION = '1.0.14'
PROGRAM_NAME_VERSION = f'{SHORT_PROGRAM_NAME} v{PROGRAM_VERSION}'

DEBUGGING_THIS_MODULE = False

BACKSLASH = '\\'
NEWLINE = '\n'
EN_SPACE = ' '
EM_SPACE = ' '
NARROW_NON_BREAK_SPACE = ' '
NON_BREAK_SPACE = ' ' # NBSP
WJ = '\u2060' # word joiner (makes Hebrew displays on console ugly and hard to read)


def formatParallelVerseSecondaryLine( secondaryHtml:str ) -> str:
    """Keep a secondary line's break, indentation and parentheses inside its hideable wrapper."""
    # Modernised book introductions can contain block elements, which cannot go in a span.
    containerTag = 'div' if '<div ' in secondaryHtml or '<p ' in secondaryHtml else 'span'
    return f'''\n<{containerTag} class="parallelVerseSecondary"><br>   ({secondaryHtml.replace('<br>','<br>   ')})</{containerTag}>'''
# end of formatParallelVerseSecondaryLine


def createParallelVersePages( level:int, folder:Path, state:State ) -> bool:
    """
    """
    if BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 5: fnPrint( DEBUGGING_THIS_MODULE, f"createParallelVersePages( {level}, {folder}, {state.BibleVersions} )" )
    assert level == 1
    prepareSubstitutedVersions(state)

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"\ncreateParallelVersePages( {level}, {folder}, {state.BibleVersions} )" )
    try: os.makedirs( folder )
    except FileExistsError: pass # they were already there

    # Move SR-GNT and UHB and BrLXX and Brenton up after OET-RV and OET-LV
    parallelVersions = state.BibleVersions[:]
    try:
        parallelVersions.remove('SR-GNT'); parallelVersions.insert( 3, 'SR-GNT' )
        parallelVersions.remove('UHB'); parallelVersions.insert( 4, 'UHB' )
        parallelVersions.remove('BrLXX'); parallelVersions.insert( 5, 'BrLXX' ) # These three LXX versions only exist for OT books (so don't appear on NT pages)
        parallelVersions.remove('BrTr'); parallelVersions.insert( 6, 'BrTr' )
        parallelVersions.remove('NETS'); parallelVersions.insert( 7, 'NETS' )
    except ValueError as e:
        if state.UPDATE_ACTUAL_SITE_WHEN_BUILT_FLAG and not state.TEST_MODE_FLAG: # Ignore missing versions in test modes
            raise e

    # Load version comments
    state.versionComments = {}
    with open( '../datasets/VersionComments.tsv', 'rt', encoding='utf-8' ) as versionCommentsFile:
        for ll,line in enumerate( versionCommentsFile ):
            line = line.rstrip( '\n' )
            assert line.count( '\t' ) == 3 # Four columns
            if ll == 0:
                assert line == 'Version\tVerseReference\tOptionalTextSegment\tComment'
                continue
            versionAbbreviation, verseRef, optionalTextSegment, comment = line.split( '\t' )
            if versionAbbreviation not in state.versionComments: state.versionComments[versionAbbreviation] = {}
            assert verseRef not in state.versionComments[versionAbbreviation] # or this duplicate would be lost
            state.versionComments[versionAbbreviation][verseRef] = (optionalTextSegment,comment)
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  Loaded {ll:,} version comments for {len(state.versionComments)} different versions." )

    # Prepare the book links
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"Discovered par {len(state.allBBBs)} books across {len(state.preloadedBibles)} versions: {state.allBBBs}" )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"Reordered to par {len(reorderBooksForOETVersions(state.allBBBs))} books across {len(state.preloadedBibles)} versions: {reorderBooksForOETVersions(state.allBBBs)}" )
    navigationBBBs = navigationBookList(reorderBooksForOETVersions(state.allBBBs), state, 'parallel')
    BBBLinks, BBBNextLinks = [], []
    for BBB in navigationBBBs:
        ourTidyBBB = getOETTidyBBB( BBB )
        ourTidyBBBwithNotes = getOETTidyBBB( BBB, addNotes=True )
        BBBLinks.append( f'''<a title="{bookName(BBB,'OET')}" href="{BBB}/index.htm#Top">{ourTidyBBBwithNotes}</a>''' )
        BBBNextLinks.append( f'''<a title="{bookName(BBB,'OET')}" href="../{BBB}/index.htm#Top">{ourTidyBBBwithNotes}</a>''' )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 3:
        vPrint( 'Info', DEBUGGING_THIS_MODULE, f"Have par {len(BBBNextLinks)} book links: {BBBNextLinks}" )

    # Now create the actual parallel pages
    state.versesWithImages = defaultdict( list )
    state.possibleUnmatchedProperNames = set()
    mpBookParameters = [] # (level, folder, BBB, BBBNextLinks, parallelVersions) tuples for the forked workers
    for BBB in navigationBBBs:
        if not state.TEST_MODE_FLAG or BBB in state.TEST_BOOK_LIST: # Don't need parallel pages for non-test books
            if BibleOrgSysGlobals.maxProcesses > 1 \
            and not BibleOrgSysGlobals.alreadyMultiprocessing: # Use multiprocessing for these parallel verse pages
                mpBookParameters.append( (level, folder, BBB, BBBNextLinks, parallelVersions) )
            else: # no multiprocessing available -- do this book sequentially
                createParallelVersePagesForBook( level, folder, BBB, BBBNextLinks, parallelVersions, state )
    if mpBookParameters:
        # Pre-load spell-check dictionaries and name sets in the parent process before forking.
        # Each forked child inherits these via copy-on-write, so the lazy-load guard inside
        # spellCheckAndMarkHTMLText() (which checks len(AMERICAN_WORD_SET) < 10_000) will be
        # False in every child — avoiding redundant file I/O per book.
        if state.DO_SPELL_CHECKS_FLAG:
            load_dict_sources()
            load_OET_LV_names()
            load_OET_RV_names()
        getVerseMetaInfoHtml( 'GEN', '1', '1', state.navigationVersification ) # Pre-load before forking so workers inherit the table.
        # NOTE: We use an explicit 'fork' context because Python 3.14 changed the default start method
        #        to 'forkserver' which would NOT inherit our huge module-level state (12 GiB of Bibles).
        #        Forked children share that memory copy-on-write, so this costs almost nothing extra.
        # NOTE: Outputs (including error and warning messages) from the various books may be interspersed.
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"\nCreating {'TEST ' if state.TEST_MODE_FLAG else ''}parallel verse pages for {len(mpBookParameters):,} books using {BibleOrgSysGlobals.maxProcesses:,} forked processes…" )
        results = runParallelPages(_createParallelVersePagesForBook_MP, mpBookParameters,
            taskNames=[f'book {p[2]}' for p in mpBookParameters], freshProcess=True)
        assert len(results) == len(mpBookParameters)
        # Merge back into OUR state what the children collected for us (their state changes died when they exited)
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"Collecting {'TEST ' if state.TEST_MODE_FLAG else ''}parallel verse page results after processing {len(mpBookParameters):,} books using {BibleOrgSysGlobals.maxProcesses:,} forked processes…" )
        for resultBool, BBB, versesWithImagesList, possibleUnmatchedProperNamesSet, spellCheckResults, substitutions in results:
            assert resultBool is True
            if versesWithImagesList: state.versesWithImages[BBB].extend( versesWithImagesList )
            state.possibleUnmatchedProperNames.update( possibleUnmatchedProperNamesSet )
            mergeSpellCheckResults( spellCheckResults )
            state.substitutedVersions.mergeWorkerResult(substitutions)
    # Some source addresses (e.g. OET-LV MAL 3:19) lie outside English page
    # numbering. Wait for every worker: a mapped target can be in another book.
    alternateBooks = [book for book in state.allBBBs
        if not state.TEST_MODE_FLAG or book in state.TEST_BOOK_LIST]
    createAlternateVersePages(folder, alternateBooks, state, 'parallel')
    saveSubstitutedVersions(state)
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 3:
        vPrint( 'Info', DEBUGGING_THIS_MODULE, f"\nPossible Unmatched Proper Names ({len(state.possibleUnmatchedProperNames):,}) {sorted(state.possibleUnmatchedProperNames)}" )

    # Create index page
    filename = 'index.htm'
    filepath = folder.joinpath( filename )
    top = makeTop(level, None, 'parallelVerse', None, state,
            metadata=studyIndexMetadata('Parallel translations'))
    # WAS state.BBBLinks['OET-RV'] as first parameter to makeBookNavListParagraph() but that didn't display other books
    indexHtml = f'''{top}<h1 id="Top">Parallel verse pages</h1>
<h2>Index of books</h2>
<p class="note">Each page only contains a single verse with minimal formatting, but displays it in a large number of different versions to enable analysis of different translation decisions. Study notes, theme notes, and translation notes will also be displayed, although not every verse has these.</p>
<p class="note">Generally the older versions are nearer the bottom, and so reading from the bottom to the top can show how many English vocabulary and punctuation decisions propagated from one version to another.</p>
<p class="note">If you're looking for a less complex list, our simpler <a href="{'../'*level}lst/">verse list pages</a> have less extra information making them simpler to parse and compare.</p>
{makeBookNavListParagraph( BBBLinks, 'ParallelIndex', state )}
<p class="note"><small>Note: We would like to display more English Bible versions on these parallel pages to assist Bible translation research, but copyright restrictions from the commercial Bible industry and refusals from publishers greatly limit this. (See the <a href="https://SellingJesus.org/graphics">Selling Jesus</a> website for more information on this problem.)</small></p>
{makeBottom( level, None, 'parallelVerse' )}'''
    indexHtml = addReferenceNavigation(indexHtml)
    assert checkHtml( 'parallelIndex', indexHtml )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  createParallelVersePages() finished processing {len(state.allBBBs)} books: {state.allBBBs}" )

    return True
# end of createParallelVersePages.createParallelVersePages


def _createParallelVersePagesForBook_MP( parameters ) -> tuple[bool,str,list,set,tuple,tuple]:
    """
    Multiprocessing version! (forked children inherit our module-level state copy-on-write)

    Parameter is a 5-tuple containing the level, destination folder, BBB book code,
        next-book links, and the reordered list of parallel version abbreviations.
    Returns a 6-tuple containing the True result of createParallelVersePagesForBook plus the BBB,
        this book's versesWithImages list, its possibleUnmatchedProperNames set, and its
        collected spell-check results and derived-edition additions -- because changes that a child process makes
        to the inherited state are lost when it exits.
    """
    # fnPrint( DEBUGGING_THIS_MODULE, f"_createParallelVersePagesForBook_MP( {parameters[:3]}… )" )
    level, folder, BBB, BBBNextLinks, parallelVersions = parameters
    prepareSubstitutedVersions(state).startWorker()
    resultBool = createParallelVersePagesForBook( level, folder, BBB, BBBNextLinks, parallelVersions, state )
    assert resultBool is True
    return ( resultBool, BBB, list(state.versesWithImages.get(BBB,())),
                set(state.possibleUnmatchedProperNames), collectSpellCheckResults(),
                state.substitutedVersions.workerResult() )
# end of createParallelVersePages._createParallelVersePagesForBook_MP


class UntranslatedVerseError( Exception ): pass

ENTIRE_FOOTNOTE_REGEX = re.compile( '\\\\f .+?\\\\f\\*' )
FIRST_PAIRED_VERSIONS, SECOND_PAIRED_VERSIONS = ('BSB','WEBBE'), ('MSB','WMBB')
def createParallelVersePagesForBook( level:int, folder:Path, BBB:str, BBBLinks:list[str], parallelVersions:list[str], state:State ) -> bool:
    """
    Create a page for every Bible verse
        displaying the verse for every available version.
    """
    if BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 5: fnPrint( DEBUGGING_THIS_MODULE, f"createParallelVersePagesForBook( {level}, {folder}, {BBB}, {BBBLinks}, {state.BibleVersions} )" )
    # Page addresses must not depend on version order, loaded subsets, or a
    # source's native numbering (e.g. original Malachi has only three chapters).
    referenceSystem = navigationVersification(state.navigationVersification)
    try: numChapters = referenceSystem.getNumChapters(BBB)
    except KeyError: numChapters = None
    if not numChapters:
        logging.warning(f'Skipping parallel book {BBB}: no chapter information in '
            f'navigation versification {state.navigationVersification!r}')
        return True
    BBBFolder = folder.joinpath(f'{BBB}/')
    BBBLevel = level + 1
    isOT = bos_books_codes_py.is_old_testament_nr( BBB )
    isDC = bos_books_codes_py.is_deuterocanon_nr( BBB )
    isNT = bos_books_codes_py.is_new_testament_nr( BBB )
    if BBB == 'LAO':
        # LAO is Latin: none of the Greek/Hebrew source editions or Brenton apply.
        parallelVersions = [version for version in parallelVersions
            if state.BibleLanguages.get(version) not in ('GRK','HEB') and version != 'BrTr']

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  createParallelVersePagesForBook {BBBLevel}, {BBBFolder}, {BBB} from {len(BBBLinks)} books, {len(state.BibleVersions)} versions…" )
    try: os.makedirs( BBBFolder )
    except FileExistsError: pass # they were already there

    # We don't want the book link for this book to be a recursive link, so remove <a> marking
    ourTidyBBB = getOETTidyBBB( BBB )
    ourTidyBBBwithNotes = getOETTidyBBB( BBB, addNotes=True )
    ourTidyBbb = getOETTidyBBB( BBB, titleCase=True )
    ourTidyBbbWithNotes = getOETTidyBBB( BBB, titleCase=True, addNotes=True )
    adjBBBLinksHtml = makeBookNavListParagraph( BBBLinks, 'ParallelVerse', state, currentBBB=BBB )

    displayedVersions = [version for version in parallelVersions
        if not state.TEST_VERSIONS_ONLY or version in state.TEST_VERSIONS_ONLY]
    verseListFirstVerses = verseNavigationFirstVerses(BBB, numChapters, displayedVersions, state, requireVerseZeroText=True)
    chapterStartVerses = verseListFirstVerses if BBB=='PSA' else {c:1 for c in range(1,numChapters+1)}
    interlinearFirstVerses = (verseNavigationFirstVerses(BBB, numChapters, ('OET-LV','OET-RV'), state, requireVerseZeroText=True)
        if BBB in state.booksToLoad['OET'] else {})
    # Parallel includes chapter notes even when no translation supplies verse zero.
    firstVerses = {c:0 for c in range(1, numChapters+1)}

    vLinksList = []
    detailsLink = f''' <a title="Show details about these works" href="{'../'*(BBBLevel)}AllDetails.htm#Top">©</a>'''
    hideFieldsButton = ' <button type="button" id="__ID__FieldsButton" title="Hide historical translations" onclick="hide_show_fields()">↕</button>'
    hideTransliterationsButton = ' <button type="button" id="__ID__TransliterationsButton" title="Hide transliterations, etc." onclick="hide_show_transliterations()">ⱦ</button>'
    if numChapters >= 1:
        lastNumVerses = 0
        for c in [-1, *range(1, numChapters+1)]:
            C = str( c )
            introLinks = [] if c==-1 else ['<a title="Go to parallel intro page" href="Intro.htm#Top">Intro</a>']
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 3:
                vPrint( 'Info', DEBUGGING_THIS_MODULE, f"      Creating {'TEST ' if state.TEST_MODE_FLAG else ''}parallel pages for {BBB} {C}…" )

            chapterLinksParagraph = f'''<p class="chLst" id="chLst">{ourTidyBBBwithNotes} {' '.join( introLinks + [f'<a title="Go to parallel verse page" href="C{ps}V{chapterStartVerses[ps]}.htm#vsLst">Sg{ps}</a>' for ps in range(1,numChapters+1) if ps!=c] )}</p><!--chLst-->''' \
                if BBB=='PSA' else \
                    f'''<p class="chLst" id="chLst">{ourTidyBbbWithNotes} {' '.join( introLinks + [f'<a title="Go to parallel verse page" href="C{chp}V1.htm#vsLst">C{chp}</a>' for chp in range(1,numChapters+1) if chp!=c] )}</p><!--chLst-->'''

            introLink = f'''<a title="Go to book intro" href="Intro.htm#__ID__">B</a> {f'<a title="Go to chapter intro" href="C{c}V0.htm#__ID__">I</a> ' if c!=-1 else ''}'''
            firstVerse = firstVerses.get(c, 1)
            leftCLink = f'<a title="Go to previous chapter" href="C{c-1}V{chapterStartVerses[c-1]}.htm#__ID__">◄</a> ' if c>1 else ''
            rightCLink = f' <a title="Go to first chapter" href="C1V{chapterStartVerses[1]}.htm#__ID__">►</a>' if c==-1 \
                    else f' <a title="Next chapter" href="C{c+1}V{chapterStartVerses[c+1]}.htm#__ID__">►</a>' if c<numChapters \
                    else ''
            numVerses = 0 if c == -1 else referenceSystem.getNumVerses(BBB, C)
            if numVerses is None: # something unusual
                logging.error( f"createParallelVersePagesForBook: no verses found for {BBB} {C}" )
                continue
            verseEntriesForChapterMap = {} # (Bible identity, native book, native chapter) -> entries
            for v in range( 0, numVerses+1 ):
                V = str( v )
                parRef = f'{BBB}_{C}:{V}'
                # Use EM_SPACE for both the reference and the verse choices.
                vLinksPar = '' if c==-1 else f'''<p class="vsLst" id="vsLst">{ourTidyBbbWithNotes} {C} {' '.join( [f'<a title="Go to parallel verse page" href="C{C}V{vv}.htm#Top">V{vv}</a>'
                                for vv in ([0] if firstVerse==0 else []) + list(range(1,numVerses+1,5 if numVerses>100 else 4 if numVerses>80 else 3 if numVerses>60 else 2 if numVerses>40 else 1)) if vv!=v] )}</p><!--vsLst-->'''
                doneHideablesDiv = False
                greekWords = {}; greekVersionKeysHtmlSet = set()
                textHtmlBSB = textHtmlWEB = footnotesHtmlSaved = ''

                # The following all have a __ID__ string than needs to be replaced
                if v > 3:
                    leftCLink = f'<a title="Go to start of chapter" href="C{c}V{chapterStartVerses[c]}.htm#__ID__">◄</a> ' # instead of PREVIOUS chapter
                # Intro.htm and all chapter introductions are always generated.
                leftVLink = '<a title="Previous page (book intro)" href="Intro.htm#__ID__">←</a> ' if c==1 and v==0 \
                        else f'<a title="Previous page (chapter intro)" href="C{C}V0.htm#__ID__">←</a> ' if v==1 \
                        else f'<a title="Previous verse" href="C{C}V{v-1}.htm#__ID__">←</a> ' if v>firstVerse \
                        else f'<a title="Previous chapter (last verse)" href="C{c-1}V{lastNumVerses}.htm#__ID__">↨</a> ' if c>1 \
                        else ''
                if c>1 and v==1:
                    leftVLink = f'<a title="Previous chapter (last verse)" href="C{c-1}V{lastNumVerses}.htm#__ID__">↨</a> {leftVLink}'
                rightVLink = f' <a title="Next page (first chapter)" href="C1V{chapterStartVerses[1]}.htm#__ID__">→</a>' if c==-1 \
                        else f' <a title="Next verse" href="C{C}V{v+1}.htm#__ID__">→</a>' if v<numVerses \
                        else f' <a title="Next chapter (first verse)" href="C{c+1}V{chapterStartVerses[c+1]}.htm#__ID__">→</a>' if c<numChapters \
                        else ''
                hasVerseListPage = c>0 and v>=verseListFirstVerses[c]
                hasInterlinearPage = c in interlinearFirstVerses and v>=interlinearFirstVerses[c]
                verseListLink = f''' <a title="Simple verse list view" href="{'../'*BBBLevel}lst/{BBB}/C{C}V{V}.htm#Top">≡</a>''' if hasVerseListPage else ''
                interlinearLink = f''' <a title="Interlinear verse view" href="{'../'*BBBLevel}ilr/{BBB}/C{C}V{V}.htm#Top">═</a>''' if hasInterlinearPage else ''
                navLinks = f'<p id="__ID__" class="vNav">{leftCLink}{leftVLink}{ourTidyBbbWithNotes} Book Introductions <a title="Go to __WHERE__ of page" href="#__LINK__">__ARROW__</a>{rightVLink}{rightCLink}{verseListLink}{interlinearLink}{detailsLink}{hideFieldsButton}{hideTransliterationsButton}</p>' if c==-1 \
                        else f'<p id="__ID__" class="vNav">{introLink}{leftCLink}{leftVLink}{ourTidyBbbWithNotes} {C}:{V} <a title="Go to __WHERE__ of page" href="#__LINK__">__ARROW__</a>{rightVLink}{rightCLink}{verseListLink}{interlinearLink}{detailsLink}{hideFieldsButton}{hideTransliterationsButton}</p>'

                debugKJBCompareBit = False #parRef == 'PSA_68:6'
                ancientRefsToPrint = () # ('SA1_31:13',) # For debugging
                cleanedModernisedKJB1769TextHtml = depunctuatedCleanedModernisedKJB1769TextHtml = '' # These two are only used for comparisons -- they're not displayed on the page anywhere
                parallelHtml = getVerseMetaInfoHtml( BBB, C, V, state.navigationVersification )
                referenceMaterialHtml = passageReferenceMaterial(BBBLevel,(BBB,C,V),state.navigationVersification,state)
                draftColourKeyMarker = '<!--DC draft colour key-->'
                for versionAbbreviation in parallelVersions: # our adjusted order
                    if versionAbbreviation == 'OET': continue # Skip this pseudo-version as we have both OET-RV and OET-LV instead
                    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
                        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"    createParallelVersePagesForBook {parRef} processing {versionAbbreviation}…" )
                    assert not parallelHtml.endswith( '\n' )

                    if state.TEST_VERSIONS_ONLY and versionAbbreviation not in state.TEST_VERSIONS_ONLY:
                        continue
                    if versionAbbreviation in (state.VERSIONS_WITHOUT_NT) and isNT:
                        continue
                    if versionAbbreviation in (state.VERSIONS_WITHOUT_OT) and isOT:
                        continue # Skip non-NT books for Koine Greek NT
                    if isDC and versionAbbreviation not in state.VERSIONS_WITH_APOCRYPHA:
                        continue
                    if versionAbbreviation in ('TOSN','TTN','SOTN','UTN'):
                        continue # We handle the notes separately at the end

                    if referenceMaterialHtml and versionAbbreviation not in ('OET-RV','OET-LV','SR-GNT','UHB'):
                        # The preceding source-language row includes its key. This
                        # puts reference material before BrLXX (OT) or GHT (NT).
                        parallelHtml += f'{NEWLINE if parallelHtml else ""}{referenceMaterialHtml}'
                        referenceMaterialHtml = ''

                    if not doneHideablesDiv and versionAbbreviation not in ('OET-RV','OET-LV', 'SR-GNT','UHB', 'BrLXX','BrTr','NETS', 'GHT', 'ULT','UST', 'NET', 'BSB','MSB','BLB'):
                        assert not parallelHtml.endswith( '\n' )
                        # Introductions can have neither metadata nor preceding Bible text.
                        parallelHtml = f'{parallelHtml}{NEWLINE if parallelHtml else ""}<div class="hideables">\n<hr style="width:60%;margin-left:0;margin-top: 0.3em">'
                        doneHideablesDiv = True

                    thisBible = state.preloadedBibles[versionAbbreviation]
                    # thisBible.loadBookIfNecessary( BBB )
                    try:
                        versePortions, combinedLabel = parallelVersePassage(
                            versionAbbreviation, thisBible, (BBB,C,V), state, verseEntriesForChapterMap)
                    except VersificationMappingError as error:
                        result = error.result
                        logging.warning(f'{versionAbbreviation} {parRef}: {error}')
                        warningText = f'Verse alignment unavailable ({result.status.value}).'
                        parallelHtml += f'{NEWLINE if parallelHtml else ""}<p id="{versionAbbreviation}" class="parallelVerse"><span class="wrkName">{versionAbbreviation}</span> <span class="noVerse"><small>{warningText}</small></span></p>'
                        continue
                    except KeyError as error:
                        if versionAbbreviation in state.selectedVersesOnlyVersions or c == -1 or v == 0:
                            continue
                        missingRef = getattr(error, 'reference', (BBB,C,V))
                        nativeReferences = f'{missingRef[0]} {missingRef[1]}:{missingRef[2]}'
                        missingWhat = 'book' if isinstance(error, MissingMappedBookError) else 'verse'
                        warningText = f'No {versionAbbreviation} {nativeReferences} {missingWhat} available'
                        logging.warning(warningText)
                        parallelHtml += f'{NEWLINE if parallelHtml else ""}<p id="{versionAbbreviation}" class="parallelVerse"><span class="wrkName">{versionAbbreviation}</span> <span class="noVerse"><small>{warningText}</small></span></p>'
                        continue
                    versionHasDraftColours = False
                    for portionNumber, (nativeReference, verseEntryList, contextList) in enumerate(versePortions):
                        sourceBBB, sourceC, sourceV = nativeReference
                        sourceChapter, sourceVerse = int(sourceC), getSmallLeadingInt(sourceV)
                        sourceRef = f'{sourceBBB}_{sourceC}:{sourceV}'
                        sourceAdjC = 'Intro' if sourceChapter == -1 else f'C{sourceC}'
                        textHtml = None
                        footnotesHtml = translatedFootnotesHtml = ''
                        if versionAbbreviation in state.selectedVersesOnlyVersions: # then thisBible is NOT a Bible object, but a dict
                            try:
                                prefix = ''
                                verseText = verseEntryList
                                if verseText.startswith( '(' ) and verseText[1].isdigit(): # then it's probably a verse range, e.g., (21-23), esp. in MSG
                                    prefix, verseText = verseText.split( ' ', 1 )
                                    assert prefix[-1] == ')'
                                    prefix = f'<b><sup>{prefix}</sup></b>'
                                if verseText.startswith( '\\s1 ' ):
                                    verseText.replace( '\\s1 ', '\\s1 <b>', 1 ).replace( '\n', '</b>\n', 1 )
                                verseText = ENTIRE_FOOTNOTE_REGEX.sub( '<sup>†</sup>', verseText ) # Just leave a mark where the footnotes were
                                vHtml = f'{prefix}{verseText}' \
                                    .replace( '\\p ', '\n<br>¶&nbsp;' ) \
                                    .replace( '\\q1 ', '\n<br>&nbsp;&nbsp;' ) \
                                    .replace( '\\q2 ', '\n<br>&nbsp;&nbsp;&nbsp;&nbsp;⇔' ) \
                                    .replace( '\\q3 ', '\n<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;⇔' ) \
                                    .replace( '\\m ', '\n<br>' ) \
                                    .replace( '\\b', '\n<br> ' ) \
                                    .replace( '\\pc ', '\n<br>&nbsp;&nbsp;&nbsp;&nbsp;' ) \
                                    .replace( '\\li1 ', '\n<br>•&nbsp;' ) \
                                    .replace( '\\li2 ', '\n<br>&nbsp;◦&nbsp;' ) \
                                    .replace( '\\li3 ', '\n<br>&nbsp;&nbsp;•&nbsp;' ) \
                                    .replace( '\\d ', '◊ ' ) \
                                    .replace( '\\s1 ', '\n<br>' ) \
                                    .replace( '\\s2 ', '\n<br>' ) \
                                    .replace( '\\s3 ', '\n<br>' ) \
                                    .replace( '\n\n', '\n' )
                                # if versionAbbreviation=='CSB' and BBB=='RUT' and 'ORD' in verseText: print( f"{versionAbbreviation} {parRef} {verseText=}" )
                                vHtml = vHtml.strip() \
                                    .replace( '\\it ', '<i>' ).replace( '\\it*', '</i>' ) \
                                    .replace( '\\em ', '<em>' ).replace( '\\em*', '</em>' ) \
                                    .replace( '\\add ', '<span class="add">' ).replace( '\\add*', '</span>' ) \
                                    .replace( '\\nd LORD\\nd*', '\\nd L<span class="ndORD">ORD</span>\\nd*' ) \
                                    .replace( '\\nd LORDE\\nd*', '\\nd L<span class="ndORD">ORDE</span>\\nd*' ) \
                                        .replace( '\\nd ', '<span class="nd">' ).replace( '\\nd*', '</span>' ) \
                                    .replace( '\\wj ', '<span class="wj">' ).replace( '\\wj*', '</span>' ) \
                                    .replace( '\\qs ', '<span class="qs">' ).replace( '\\qs*', '</span>' )
                                    # .replace( '\n', '\n<br>' )
                                for possiblePrefix in ('\n','<br>','\n'): # only leave these if they're in the middle of the verse
                                    vHtml = vHtml.removeprefix( possiblePrefix )
                                # if versionAbbreviation=='CSB' and BBB=='RUT' and C=='2' and 'ORD' in verseText: print( f"{versionAbbreviation} {parRef} {vHtml=}" ); assert False, "We want to stop here"
                                assert '\\' not in vHtml, f"{versionAbbreviation} {sourceRef} {vHtml=}"
                                assert '*' not in vHtml, f"{versionAbbreviation} {sourceRef} {vHtml=}"
                                assert '<br><br>' not in vHtml, f"{versionAbbreviation} {sourceRef} {vHtml=}"
                                if versionAbbreviation == 'SLBL': # We provide a direct link to their website
                                    vHtml = f'{vHtml} <a title="Go to the SLBL translation" href="https://psalms.scriptura.org/w/Psalm_Overview_{sourceC}#Close-but-Clear_Translation">‡</a>'
                                vHtml =  f'''<p id="{versionAbbreviation}" class="parallelVerse"><span class="wrkName"><a title="Go to {state.BibleNames[versionAbbreviation]} copyright info" href="{'../'*BBBLevel}AllDetails.htm#{versionAbbreviation}">{versionAbbreviation}</a></span> {vHtml}</p>'''
                            except KeyError:
                                vHtml = None # We display nothing at all for these versions that only have a few selected verses
                        else: # should be a Bible object
                            try:
                                # Entries were fetched as a complete mapped group before rendering.
                                if 'GNT' in versionAbbreviation and len(versePortions) == 1:
                                    plainGreekText = getPlainText( verseEntryList )
                                    if versionAbbreviation == 'SBL-GNT':
                                        plainGreekText = plainGreekText.replace('1','').replace('2','') # 1 Cor 12:10
                                    greekWords[versionAbbreviation] = plainGreekText
                                    greekWords[f'{versionAbbreviation}_NoPunct'] = removeGreekPunctuation(  greekWords[versionAbbreviation] )
                                    try:
                                        greekWords[f'{versionAbbreviation}_NoAccents'] = removeGreekAccents( greekWords[f'{versionAbbreviation}_NoPunct'] )
                                    except Exception as exc:
                                        # print( f"\n{parRef} {versionAbbreviation}\n{greekWords[f'{versionAbbreviation}_NoPunct']=}" )
                                        raise exc
                                    # print( f"\n{parRef} {versionAbbreviation}\n{greekWords[f'{versionAbbreviation}_NoPunct']=}\n{greekWords[f'{versionAbbreviation}_NoAccents']=}" )
                                if 'OET' in versionAbbreviation: # A few special handling features
                                    assert isinstance( thisBible, ESFMBible.ESFMBible )
                                    if versionAbbreviation == 'OET-LV' and sourceChapter>= 1 and sourceVerse >= 1:
                                        rememberPossibleUnmatchedProperNames( sourceRef, verseEntryList, state )
                                textHtml = convertVerseEntryListToHtml( BBBLevel, versionAbbreviation, (sourceBBB,sourceC,sourceV), 'parallelVerse', contextList, verseEntryList, basicOnly=(sourceChapter!=-1), state=state, livenWordLinks=('OET' in versionAbbreviation) or thisBible.abbreviation in ('BSB','MSB') )
                                if versionAbbreviation == 'OET-RV': # This is the only parallel version with cross-references included
                                    footnoteFreeTextHtml = footnotesHtml = '' # Any footnotes have been left in textHtml so no need for a separate container
                                else: # no cross-references were asked for here for other versions
                                            # An exception is https://Freely-Given.org/OBD/KJB-1611/byC/ESG_Intro.htm#Top
                                    assert textHtml.count('<hr ')<(3 if versionAbbreviation=='KJB-1611' else 2), f"{versionAbbreviation} {sourceBBB} {sourceC}:{sourceV} ({textHtml.count('<hr ')}) {textHtml=}"
                                    textHtml, footnoteFreeTextHtml, footnotesHtml = handleAndExtractFootnotes( versionAbbreviation, textHtml )
                                    if footnoteFreeTextHtml.endswith( ' </span>' ): # e.g., in BrLXX
                                        footnoteFreeTextHtml = f'{footnoteFreeTextHtml[:-8]}</span>'
                                    # assert ' </span>' not in footnoteFreeTextHtml, f"{versionAbbreviation} {parRef} {footnoteFreeTextHtml=}"
                                if textHtml.endswith( ' </span>' ): # e.g., in BrLXX
                                    textHtml = f'{textHtml[:-8]}</span>'
                                # assert ' </span>' not in textHtml, f"{versionAbbreviation} {parRef} {textHtml=}"
                                if 'OET' in versionAbbreviation:
                                    textHtml = textHtml.replace( '~~SCHWA~~', 'ə' ) # Restore protected field in title popups
                                if versionAbbreviation not in ('TCNT','TC-GNT'): # They use this character in footnotes
                                    assert '¦' not in textHtml, f"{sourceRef} {versionAbbreviation} {textHtml=}"
                                assert not textHtml.endswith( '\n' )
                                if textHtml == '◙':
                                    NEVER_GETS_HERE
                                    raise UntranslatedVerseError

                                if versionAbbreviation == 'KJB-1611':
                                    textHtml = textHtml.replace( 'class="add"', 'class="add_KJB-1611"' )
                                elif 'OET' not in versionAbbreviation:
                                    # Hardwire added words in non-OET versions to italics
                                    textHtml = convert_adds_to_italics( textHtml, f'OET parallel verse {sourceRef}' )

                                if versionAbbreviation == 'OET-RV':
                                    # if BBB=='MRK' and C=='7' and V=='16': print( f"AAA {parRef} {versionAbbreviation} {textHtml=}" )
                                    textHtml = do_OET_RV_HTMLcustomisations( f'ParallelVerseTxt={sourceRef}', textHtml )
                                    if state.DO_SPELL_CHECKS_FLAG and sourceRef not in ('JOB_24:1','PSA_8:5','EZE_-1:0',): # TODO Check these out
                                        textHtml = spellCheckAndMarkHTMLText( versionAbbreviation, sourceRef, textHtml, textHtml, state ) # Puts spans around mispellings

                                elif versionAbbreviation == 'OET-LV':
                                    # if BBB=='MRK' and C=='7' and V=='16': print( f"CCC {parRef} {versionAbbreviation} {textHtml=}" )
                                    # assert '<span class="ul">_</span>HNcbsa' not in textHtml, f'''Here1 ({textHtml.count('<span class="ul">_</span>HNcbsa')}) {textHtml=}'''
                                    textHtml, footnoteFreeTextHtml, footnotesHtml = do_OET_LV_HTMLcustomisations( f"ParallelVerseTxt={sourceRef}", textHtml), do_OET_LV_HTMLcustomisations(f"ParallelVerseFF={sourceRef}", footnoteFreeTextHtml), do_OET_LV_HTMLcustomisations(f"ParallelVerseFN={sourceRef}", footnotesHtml)
                                    if state.DO_SPELL_CHECKS_FLAG and sourceRef not in ('MAT_11:21','LUK_10:13','ACT_7:2','ACT_7:4'): # TODO Check these out
                                        textHtml = spellCheckAndMarkHTMLText( versionAbbreviation, sourceRef, textHtml, textHtml, state ) # Puts spans around mispellings
                                    assert checkHtml( f"OET-LV parallel AAA for {sourceRef}", textHtml, segmentOnly=True ); assert checkHtml( f"OET-LV parallel BBB for {sourceRef}", footnoteFreeTextHtml, segmentOnly=True ); assert checkHtml( f"OET-LV parallel CCC for {sourceRef}", footnotesHtml, segmentOnly=True )
                                    # assert textHtml.count('<span class="ul">_</span>HNcbsa') < 2, f'''Here2 ({textHtml.count('<span class="ul">_</span>HNcbsa')}) {textHtml=}'''
                                    # if BBB=='MRK' and C=='7' and V=='16': print( f"DDD {parRef} {versionAbbreviation} {textHtml=}" )
                                elif versionAbbreviation == 'GHT':
                                    textHtml = do_GHT_HTMLcustomisations( f'ParallelVerseTxt={sourceRef}', textHtml )
                                elif versionAbbreviation == 'BSB': # assuming BSB comes BEFORE MSB
                                    textHtmlBSB = textHtml
                                    footnotesHtmlSaved = footnotesHtml # Save it for later comparison
                                    if state.DO_SPELL_CHECKS_FLAG:
                                        textHtml = spellCheckAndMarkHTMLText( versionAbbreviation, sourceRef, textHtml, textHtml, state ) # Puts spans around mispellings
                                elif versionAbbreviation == 'MSB' and textHtml: # assuming BSB comes BEFORE MSB
                                    if textHtml.replace( 'MSB', '' ) == textHtmlBSB.replace( 'BSB', '' ):
                                        # print( f"Skipping parallel for MSB {parRef} because same as BSB" )
                                        textHtml = "(Same as <small>BSB</small> above)" # Do we also need to adjust footnotesHtml ???
                                    # if parRef == 'NUM_25:8': print( f"{parRef}\n{adjustedTextHtmlBSB=}\n           {textHtml=}" ); assert False, "We want to stop here"
                                    else: # MSB is different -- try to highlight the first difference (that's not inside a footnote caller)
                                        anchorIx = textHtml.find( '<a title=' )
                                        fnCallerIx = textHtml.find( '<span class="fnCaller">' )
                                        insideSpan = 0
                                        for zz1, (msbChar,bsbChar) in enumerate( zip( textHtml, textHtmlBSB ) ):
                                            if fnCallerIx!=-1 and zz1 >= fnCallerIx:
                                                break # Too hard -- don't bother marking anything more here in this verse
                                            if anchorIx!=-1 and zz1 >= anchorIx: # TODO: Because we now add word links, this will likely effectively make the MSB/BSB comparison useless???
                                                break # Too hard -- don't bother marking anything more here in this verse
                                            if msbChar == '<': # Could be inside </span> or something like a footnote caller
                                                insideSpan += 1
                                                # break # Too hard -- don't bother marking anything here in this verse
                                            elif msbChar == '>': # Could be inside </span> or something like a footnote caller
                                                insideSpan -= 1
                                            if msbChar != bsbChar:
                                                # print( f"{parRef} {zz1=} {msbChar=} {bsbChar=}\n   {textHtml=}\n{textHtmlBSB=}")
                                                if not insideSpan:
                                                    for zz2 in range( zz1+1, len(textHtml) ):
                                                        nextChar = textHtml[zz2]
                                                        # print( f"{zz2=} {nextChar=}" )
                                                        if nextChar in ' <':
                                                            break
                                                    textHtml = f'''{textHtml[:zz1]}<span title="Word (or format) different in MSB" class="hilite">{textHtml[zz1:zz2]}</span>{textHtml[zz2:]}'''
                                                    break
                                        if state.DO_SPELL_CHECKS_FLAG:
                                            textHtml = spellCheckAndMarkHTMLText( versionAbbreviation, sourceRef, textHtml, textHtml, state ) # Puts spans around mispellings
                                elif versionAbbreviation in ('ULT','UST','NET','BLB','OEB','FBV','BBE','Moff','JPS','ASV','DRA','YLT','SLT','Drby','Wbstr'):
                                    if state.DO_SPELL_CHECKS_FLAG:
                                        textHtml = spellCheckAndMarkHTMLText( versionAbbreviation, sourceRef, textHtml, textHtml, state ) # Puts spans around mispellings
                                elif versionAbbreviation == 'WEBBE': # assuming WEB/WEBBE comes BEFORE WMB/WMBBB
                                    textHtmlWEB, footnotesHtmlSaved = textHtml, footnotesHtml # Save it
                                    if state.DO_SPELL_CHECKS_FLAG:
                                        textHtml = spellCheckAndMarkHTMLText( versionAbbreviation, sourceRef, textHtml, textHtml, state ) # Puts spans around mispellings
                                elif versionAbbreviation == 'WMBB': # assuming WEB/WEBBE comes BEFORE WMB/WMBB
                                    if textHtml and textHtml == textHtmlWEB.replace( 'WEBBE', 'WMBB' ):
                                        # print( f"Skipping parallel for WMB {parRef} because same as WEB" )
                                        textHtml = "(Same as above)" # Do we also need to adjust footnotesHtml ???
                                    elif state.DO_SPELL_CHECKS_FLAG:
                                        textHtml = spellCheckAndMarkHTMLText( versionAbbreviation, sourceRef, textHtml, textHtml, state ) # Puts spans around mispellings
                                    # else:
                                    #     print( f"Using parallel for WMB {parRef} because different from WEB:" )
                                    #     print( f"  {textHtmlWEB=}" )
                                    #     print( f"     {textHtml=}" )
                                elif versionAbbreviation == 'LSV':
                                    textHtml = do_LSV_HTMLcustomisations( f'ParallelVerseTxt={sourceRef}', textHtml )
                                    if state.DO_SPELL_CHECKS_FLAG:
                                        textHtml = spellCheckAndMarkHTMLText( versionAbbreviation, sourceRef, textHtml, textHtml, state ) # Puts spans around mispellings
                                elif versionAbbreviation == 'T4T':
                                    textHtml = do_T4T_HTMLcustomisations( f'ParallelVerseTxt={sourceRef}', textHtml )
                                    if state.DO_SPELL_CHECKS_FLAG:
                                        textHtml = spellCheckAndMarkHTMLText( versionAbbreviation, sourceRef, textHtml, textHtml, state ) # Puts spans around mispellings
                                elif versionAbbreviation == 'LEB':
                                    if state.DO_SPELL_CHECKS_FLAG:
                                        textHtml = spellCheckAndMarkHTMLText( versionAbbreviation, sourceRef, textHtml, textHtml, state ) # Puts spans around mispellings
                                    textHtml = textHtml.replace('⌊','<sub>⌊</sub>').replace('⌋','<sub>⌋</sub>') # Around "idioms"
                                elif footnoteFreeTextHtml and versionAbbreviation in state.ENGLISH_VERSIONS_WITH_MODERNISED_TEXT:
                                    # See if we need to add a modernised version of this text underneath the main/original text ???
                                    # print( f"{versionAbbreviation} {parRef} {footnoteFreeTextHtml=}")
                                    # rawTextHtml = footnoteFreeTextHtml
                                    # if rawTextHtml.startswith( f'<span class="{versionAbbreviation}_verseTextChunk">' ):
                                    #     assert rawTextHtml.endswith( '</span>' )
                                    #     rawTextHtml = rawTextHtml[30+len(versionAbbreviation):-7]
                                    # print( f"{versionAbbreviation} {parRef} {rawTextHtml=}")
                                    # if V=='4': assert False, "We want to stop here"
                                    if versionAbbreviation == 'Wycl': # not sure why it has grave accents in it ???
                                        footnoteFreeTextHtml = footnoteFreeTextHtml.replace( '`', '' )
                                    modernisedTextHtml = getSubstitutedText( state, versionAbbreviation, sourceRef, footnoteFreeTextHtml
                                                                                    .replace('<span class="nd">L<span style="font-size:.75em;">ORDE</span></span>s','<span class="nd">L<span style="font-size:.75em;">ORD</span></span>\'S')
                                                                                    .replace('<span class="nd">L<span style="font-size:.75em;">ORD</span></span>s','<span class="nd">L<span style="font-size:.75em;">ORD</span></span>\'s'),
                                                                            allowOptions=True ) # Can return words like 'hateth/hates'
                                    if versionAbbreviation in ('KJB-1611','Bshps','Gnva','Cvdl','TNT','Wycl'):
                                        modernisedTextHtml = modernisedTextHtml.replace( 'J', 'Y' ).replace( 'Ie', 'Ye' ).replace( 'Io', 'Yo' ) \
                                                                .replace( 'Yames', 'James' ).replace( 'YDG', 'JDG' ).replace( 'YDT', 'JDT' ).replace( 'Yew', 'Jew' ) \
                                                                .replace( 'Yourney', 'Journey' ).replace( 'Yoy', 'Joy' ).replace( 'Yudge', 'Judge' ).replace( 'Yubilee', 'Jubilee' ).replace( 'Yuniper', 'Juniper' ).replace( 'Yust', 'Just' ).replace( 'KYB', 'KJB' ) # Fix overreaches
                                    modernisedTextDiffers = modernisedTextHtml != footnoteFreeTextHtml # we'll usually only show it if it changed
                                    if state.DO_SPELL_CHECKS_FLAG:
                                        modernisedTextHtml = spellCheckAndMarkHTMLText( versionAbbreviation, sourceRef, modernisedTextHtml, footnoteFreeTextHtml, state ) # Puts spans around mispellings

                                    # end of removeVersePunctuationForComparison function
                                    # (see the Rust port below the module docstring/changelog comment)

                                    # if versionAbbreviation == 'BSB':
                                    #     # if parRef in ancientRefsToPrint: print( f"AA {versionAbbreviation} {parRef} ({len(modernisedTextHtml)}) {modernisedTextHtml=}" )
                                    #     # NOTE: cleanedModernisedKJB1769TextHtml and depunctuatedCleanedModernisedKJB1769TextHtml are only used for comparisons -- they're not displayed on the page anywhere
                                    #     cleanedModernisedBSBTextHtml = ( modernisedTextHtml.replace( versionAbbreviation, '' )
                                    #                                             .replace( '⇔ ', '' )
                                    #                                             .replace( '<br> ', '') # (with en-space) after Psalm titles
                                    #                                             #.replace( 'J', 'Y' ).replace( 'Benjam', 'Benyam' ).replace( 'ij', 'iy' ).replace( 'Ij', 'Iy' ).replace( 'Ie', 'Ye' )
                                    #                                             .replace( '<span class="wj">', '' ).replace( '</span>', '' )
                                    #                                             .replace( '  ', ' ' ).replace( '> ', '>' ).replace( ' \n', '\n')
                                    #                                             .strip() ) # Not sure why there's so many superfluous spaces in this text ???
                                    #     depunctuatedCleanedModernisedBSBTextHtml = removeVersePunctuationForComparison( cleanedModernisedBSBTextHtml )
                                    if versionAbbreviation == 'KJB-1769':
                                        # if parRef in ancientRefsToPrint: print( f"AA {versionAbbreviation} {parRef} ({len(modernisedTextHtml)}) {modernisedTextHtml=}" )
                                        # NOTE: cleanedModernisedKJB1769TextHtml and depunctuatedCleanedModernisedKJB1769TextHtml are only used for comparisons -- they're not displayed on the page anywhere
                                        cleanedModernisedKJB1769TextHtml = ( modernisedTextHtml.replace( versionAbbreviation, '' )
                                                                                .replace( '⇔ ', '' )
                                                                                .replace( '<br> ', '') # (with en-space) after Psalm titles
                                                                                .replace( 'J', 'Y' ).replace( 'Yames', 'James' ).replace( 'Benjam', 'Benyam' ).replace( 'ij', 'iy' ).replace( 'Ij', 'Iy' ).replace( 'Ie', 'Ye' )
                                                                                .replace( '<span class="wj">', '' ).replace( '</span>', '' )
                                                                                .replace( '  ', ' ' ).replace( '> ', '>' ).replace( ' \n', '\n')
                                                                                .strip() ) # Not sure why there's so many superfluous spaces in this text ???
                                        depunctuatedCleanedModernisedKJB1769TextHtml = removeVersePunctuationForComparison( cleanedModernisedKJB1769TextHtml )
                                        if sourceRef in ancientRefsToPrint: print( f"BB {versionAbbreviation} {sourceRef} ({len(depunctuatedCleanedModernisedKJB1769TextHtml)}) {depunctuatedCleanedModernisedKJB1769TextHtml=}" )
                                    # if versionAbbreviation=='KJB-1611' and parRef in ancientRefsToPrint: print( f"CC {versionAbbreviation} {parRef} ({len(modernisedTextHtml)}) {modernisedTextHtml=}")
                                    # NOTE: cleanedModernisedTextHtml and depunctuatedCleanedModernisedTextHtml are only used for comparisons -- they're not displayed on the page anywhere
                                    cleanedModernisedTextHtml = ( modernisedTextHtml.replace( versionAbbreviation, '' )
                                                                            .replace( 'ij', 'iy' )
                                                                            .replace( '<span class="wj">', '' )
                                                                            # .replace( '<span style="fontsize75em">', '' ) # Where does this come from???
                                                                            .replace( '</span>', '' )
                                                                            .replace( 'Yuniper', 'Juniper' )
                                                                            .replace( 'Yesus/Yeshua', 'Yesus' ) )
                                    depunctuatedCleanedModernisedTextHtml = removeVersePunctuationForComparison( cleanedModernisedTextHtml )
                                    if versionAbbreviation=='KJB-1611' and sourceRef in ancientRefsToPrint: print( f"DD {versionAbbreviation} {sourceRef} same={cleanedModernisedTextHtml==cleanedModernisedKJB1769TextHtml} ({len(depunctuatedCleanedModernisedTextHtml)}) {depunctuatedCleanedModernisedTextHtml=}")
                                    # if versionAbbreviation == 'MSB' \
                                    # and cleanedModernisedTextHtml == cleanedModernisedBSBTextHtml:
                                    #     modernisedTextHtml = f"<small>{'Same as BSB above{' apart from footnotes' if footnotesHtml else ''}</small>" # (Will be placed in parentheses below)
                                    if versionAbbreviation in ('Wycl','TNT','Cvdl','Gnva','Bshps','KJB-1611') \
                                    and cleanedModernisedTextHtml == cleanedModernisedKJB1769TextHtml:
                                        modernisedTextHtml = f"<small>{'Modernised spelling is s' if modernisedTextDiffers else 'S'}ame as from KJB-1769 above{' apart from footnotes' if footnotesHtml else ''}</small>" # (Will be placed in parentheses below)
                                        if debugKJBCompareBit: print( f"{sourceRef} {versionAbbreviation} {modernisedTextHtml}" )
                                    elif versionAbbreviation in ('Wycl','TNT','Cvdl','Gnva','Bshps','KJB-1611') \
                                    and cleanedModernisedTextHtml.lower() == cleanedModernisedKJB1769TextHtml.lower():
                                        modernisedTextHtml = f"<small>{'Modernised spelling is s' if modernisedTextDiffers else 'S'}ame as from KJB-1769 above, apart from capitalisation{' and footnotes' if footnotesHtml else ''}</small>" # (Will be placed in parentheses below)
                                        if debugKJBCompareBit: print( f"{sourceRef} {versionAbbreviation} {modernisedTextHtml}" )
                                    elif versionAbbreviation in ('Wycl','TNT','Cvdl','Gnva','Bshps','KJB-1611') \
                                    and depunctuatedCleanedModernisedTextHtml == depunctuatedCleanedModernisedKJB1769TextHtml:
                                        modernisedTextHtml = f"<small>{'Modernised spelling is s' if modernisedTextDiffers else 'S'}ame as from KJB-1769 above, apart from punctuation{' and footnotes' if footnotesHtml else ''}</small>" # (Will be placed in parentheses below)
                                        if debugKJBCompareBit: print( f"{sourceRef} {versionAbbreviation} {modernisedTextHtml}" )
                                    elif versionAbbreviation in ('Wycl','TNT','Cvdl','Gnva','Bshps','KJB-1611') \
                                    and depunctuatedCleanedModernisedTextHtml.lower() == depunctuatedCleanedModernisedKJB1769TextHtml.lower():
                                        modernisedTextHtml = f"<small>{'Modernised spelling is s' if modernisedTextDiffers else 'S'}ame as from KJB-1769 above, apart from capitalisation and punctuation{' and footnotes' if footnotesHtml else ''}</small>" # (Will be placed in parentheses below)
                                        if debugKJBCompareBit: print( f"{sourceRef} {versionAbbreviation} {modernisedTextHtml}" )
                                    elif versionAbbreviation in ('Wycl','TNT','Cvdl','Gnva','Bshps','KJB-1611') \
                                    and depunctuatedCleanedModernisedTextHtml.lower().replace( '<span class="add">', '' ) \
                                    == depunctuatedCleanedModernisedKJB1769TextHtml.lower().replace( '<span class="add">', '' ):
                                        modernisedTextHtml = f"<small>{'Modernised spelling is s' if modernisedTextDiffers else 'S'}ame as from KJB-1769 above, apart from marking of added words (and possibly capitalisation and punctuation{' and footnotes' if footnotesHtml else ''})</small>" # (Will be placed in parentheses below)
                                        if debugKJBCompareBit: print( f"{sourceRef} {versionAbbreviation} {modernisedTextHtml}" )
                                    else: # the modernised text itself will be displayed
                                        if debugKJBCompareBit and versionAbbreviation!='KJB-1769': print( f"\n{sourceRef} {versionAbbreviation} DIFFERENT" )
                                        if versionAbbreviation == 'KJB-1611':
                                            # if debugThisBit:
                                            #     print( f"  {depunctuatedCleanedModernisedKJB1769TextHtml=}" )
                                            #     print( f"  {depunctuatedCleanedModernisedTextHtml=}" )
                                            modernisedTextHtml = modernisedTextHtml.replace( 'class="add"', 'class="add_KJB-1611"' )
                                        else: # Hardwire added words to italics
                                            modernisedTextHtml = convert_adds_to_italics( modernisedTextHtml, f'Ancient parallel verse {sourceRef}' )
                                        modernisedTextHtml = modernisedTextHtml.replace( '_verseTextChunk"', '_mod"' )
                                    if versionAbbreviation=='KJB-1611' and not modernisedTextHtml.startswith('<small>') and not sourceRef.endswith( ':0' ): # Don't include chapter intros
                                        if debugKJBCompareBit:
                                            print( f"    {depunctuatedCleanedModernisedKJB1769TextHtml=}" )
                                            print( f"  KJB-1611 {depunctuatedCleanedModernisedTextHtml=}" )
                                            print( f"                              {modernisedTextHtml=}")
                                        # When the texts differ,
                                        #   try to highlight the first KJB-1611 word that differs from the KJB-1769
                                        #       (so we can see where a 1769 edit was made)
                                        differentWordHighlighted = False
                                        if debugKJBCompareBit:
                                            print( f"aaa 1769 {depunctuatedCleanedModernisedKJB1769TextHtml.replace( '<span class="_verseTextChunk">', '' ).replace( '<span class="add">', '' ).replace( ' class="', '' ).replace( ' style="', '' ).lower()}" )
                                            print( f"bbb 1611 {depunctuatedCleanedModernisedTextHtml.replace( '<span class="_verseTextChunk">', '' ).replace( '<span class="add">', '' ).replace( ' class="', '' ).replace( ' style="', '' ).lower()}" )
                                            print( f"Ccc 1611 {modernisedTextHtml.replace( '<span class="KJB-1611_mod">', '' ).replace( '<span class="add_KJB-1611">', '' ).replace( ' class="', '' ).replace( ' style="', '' ).replace( '</span>', '' ).replace( '¶ ', '' )}" )
                                        doneHighlight = False
                                        changeIndex = (modernisedTextHtml.index('>')+1) if modernisedTextHtml[0]=='<' else 0 # So we only replace words after an initial span marker
                                        for wordNum, (word1611, word1769, wordModTxt) in enumerate( zip( depunctuatedCleanedModernisedTextHtml.replace( '<span class="_verseTextChunk">', '' ).replace( '<span class="add">', '' ).replace( ' class="', '' ).replace( ' style="', '' ).lower().split(),
                                                                               depunctuatedCleanedModernisedKJB1769TextHtml.replace( '<span class="_verseTextChunk">', '' ).replace( '<span class="add">', '' ).replace( ' class="', '' ).replace( ' style="', '' ).lower().split(),
                                                                               modernisedTextHtml.replace( '<span class="KJB-1611_mod">', '' ).replace( '<span class="add_KJB-1611">', '' ).replace( ' class="', '' ).replace( ' style="', '' ).replace( '</span>', '' ).replace( '¶ ', '' ).replace( '( ', '' ).split() ) ):
                                            if debugKJBCompareBit \
                                            and not word1611==word1769==wordModTxt: print( f"  {sourceRef} LOOP {wordNum=} {doneHighlight=} {word1611=} {word1769=} {wordModTxt=}{f'/{modernisedTextHtml.count(wordModTxt)}' if modernisedTextHtml.count(wordModTxt)!=1 else ''} {changeIndex=} so '{modernisedTextHtml[changeIndex:changeIndex+20]}...'")
                                            if word1769 != word1611:
                                                if debugKJBCompareBit: print( f"  {sourceRef} {word1611=} IS DIFFERENT FROM {word1769=}" )
                                                wordModTxtAdj = removeVersePunctuationForComparison( wordModTxt )
                                                if debugKJBCompareBit:
                                                    if wordModTxtAdj != wordModTxt: print( f"        {wordModTxtAdj=} ({modernisedTextHtml.count(wordModTxtAdj)})" )
                                                    if ( 'spannd' not in wordModTxt
                                                    and '-' not in wordModTxt
                                                    and (not sourceRef.startswith('PSA_') or not sourceRef.endswith(':1')) # first verses of some Psalms have a problem with //d fields
                                                    and sourceRef not in ('KI1_10:15',) ):
                                                        assert wordModTxtAdj in modernisedTextHtml, f"{wordModTxt=} should have been in {modernisedTextHtml=}"
                                                if ( wordModTxtAdj.lower() == word1611
                                                # and (modernisedTextHtml.count(wordModTxt)==1
                                                #      or (len(wordModTxt)>0 and modernisedTextHtml.count(f' {wordModTxt}')==modernisedTextHtml.count(wordModTxt) and modernisedTextHtml.count(f'{wordModTxt} ')==modernisedTextHtml.count(wordModTxt) ) ) # Shorter words can occur inside other words too often
                                                and 'class=' not in wordModTxt
                                                and wordModTxtAdj.lower() not in ('adoniyah',) # Why???
                                                ):
                                                    if debugKJBCompareBit: print( f"  {sourceRef} {modernisedTextHtml=}" )
                                                    assert wordModTxt != 'span' or sourceRef in ('EXO_28:16','EXO_39:9'), f"  {sourceRef} {wordModTxt=} {modernisedTextHtml=}"
                                                    # wordMTadj = removeVersePunctuationForComparison( wordMT )
                                                    # Save the correct replacement until after the loop, or we can accidentally replace some of those words
                                                    # TODO: Replacing all the words (or parts of words) isn't really very satisfactory
                                                    if debugKJBCompareBit:
                                                        tempChangeIndex = max( changeIndex, modernisedTextHtml.find( wordModTxt, changeIndex ))
                                                        print( f"    PPP Now changeIndex = {tempChangeIndex} = max({changeIndex},{modernisedTextHtml.find( wordModTxt, changeIndex )}) so '{modernisedTextHtml[tempChangeIndex:tempChangeIndex+20]}...'" )
                                                    changeIndex = max( changeIndex, modernisedTextHtml.find( wordModTxt, changeIndex ))
                                                    # We get problems with 'a' or 'an' which occur inside 'span' and other words
                                                    if modernisedTextHtml[changeIndex:].startswith( f'{wordModTxt} '):
                                                        modernisedTextHtml = f"{modernisedTextHtml[:changeIndex]}{modernisedTextHtml[changeIndex:].replace('<span title="Possible misspelt word" class="spelling">', 'MMMMM' ).replace('<span','SSSSS').replace('</span>','EEEEEEE').replace( wordModTxt, f'<spanSPAN1>{wordModTxt}</span>' if doneHighlight else f'<spanSPAN2>{wordModTxt}</span>', 1 )}"
                                                        changeIndex += len( '<spanSPANx></span>' ) # Number of added characters = 18
                                                        doneHighlight = True
                                                    elif (modernisedTextHtml.count(wordModTxt)==1 and wordModTxt!='<br>') \
                                                    or (len(wordModTxt)>0 and modernisedTextHtml.count(f' {wordModTxt}')==modernisedTextHtml.count(wordModTxt) and modernisedTextHtml.count(f'{wordModTxt} ')==modernisedTextHtml.count(wordModTxt) ): # Shorter words can occur inside other words too often
                                                        modernisedTextHtml = ( f"{modernisedTextHtml[:changeIndex]}{modernisedTextHtml[changeIndex:].replace('<span title="Possible misspelt word" class="spelling">', 'MMMMM' ).replace('<span','SSSSS').replace('</span>','EEEEEEE').replace( wordModTxt, f'<spanSPAN1>{wordModTxt}</span>'
                                                                if modernisedTextHtml[changeIndex:].count(wordModTxt)==1 and not doneHighlight # Consecutive words might be just out of step
                                                                                                            else f'<spanSPAN2>{wordModTxt}</span>')}" )
                                                        changeIndex += len( '<spanSPANx></span>' ) # Number of added characters = 18
                                                        doneHighlight = True
                                                    assert '<sp<sp' not in modernisedTextHtml, f"hilighted {sourceRef} modernisedTextHtml after {wordModTxt=} replacement @ '{modernisedTextHtml[changeIndex-19:changeIndex+20]}...' from {modernisedTextHtml=}"
                                                    if debugKJBCompareBit: print( f"    QQQ Now changeIndex += 18 = {changeIndex} so '{modernisedTextHtml[changeIndex:changeIndex+20]}...'" )
                                                    differentWordHighlighted = True
                                                    if debugKJBCompareBit: print( f"  NOW {modernisedTextHtml=}" )
                                                    # break
                                            if not doneHighlight:
                                                # NOTE: The following mostly accounts for spans like '<span class="add_KJB-1611">...</span>'
                                                changeIndex += len(wordModTxt) + 1 # for the space that it was split on
                                                if modernisedTextHtml[changeIndex:].startswith( '<span class="add_KJB-1611">' ):
                                                    changeIndex += len( '<span class="add_KJB-1611">' )
                                                elif modernisedTextHtml[changeIndex:].startswith( '/span> ' ):
                                                    changeIndex += len( '</span>' )
                                        modernisedTextHtml = modernisedTextHtml.replace( 'SPAN1', ' title="Word (or format) changed in KJB-1769" class="hilite"' ) \
                                                                               .replace( 'SPAN2', ' title="Possible word (or format) changed in KJB-1769" class="possibleHilite"' ) \
                                                                               .replace( 'SSSSS', '<span' ).replace( 'EEEEEEE', '</span>' ) \
                                                                               .replace( 'MMMMM', '<span title="Possible misspelt word" class="spelling">' )# Uncover hidden spans again
                                        assert checkHtml( f"hilighted {versionAbbreviation} {sourceRef} after replacements: {modernisedTextHtml=}", modernisedTextHtml, segmentOnly=True )
                                        if not differentWordHighlighted and 'class="nd"' not in depunctuatedCleanedModernisedTextHtml:
                                            if debugKJBCompareBit: print( "CHECK THE ABOVE" )
                                            # assert False, "We want to stop here"
                                        # if parRef == 'PSA_68:6': assert False, "We want to stop here"
                                    if modernisedTextDiffers or 'KJB-1769 above' in modernisedTextHtml:
                                        # if parRef in ancientRefsToPrint: print( f"YY {versionAbbreviation} {parRef} {modernisedTextDiffers=} {modernisedTextHtml=}" )
                                        textHtml = f'{textHtml}{formatParallelVerseSecondaryLine(modernisedTextHtml)}'
                                    # elif versionAbbreviation=='KJB-1611' and parRef in ancientRefsToPrint: print( f"ZZ {versionAbbreviation} {parRef} {modernisedTextDiffers=} ({len(cleanedModernisedTextHtml)}) {cleanedModernisedTextHtml=} ({len(modernisedTextHtml)}) {modernisedTextHtml=}" )
                                elif versionAbbreviation in ('Luth','ClVg'):
                                    adjustedForeignTextHtml = None
                                    if sourceC!='-1' and sourceV!='0' and textHtml:
                                        # assert footnoteFreeTextHtml.startswith( f'<span class="{versionAbbreviation}_verseTextChunk">' ), f"{versionAbbreviation} {parRef} {footnoteFreeTextHtml=}"
                                        # assert footnoteFreeTextHtml.endswith( '</span>' )
                                        # footnoteFreeTextHtml = footnoteFreeTextHtml[30+len(versionAbbreviation):-7]
                                        # assert f'class="{versionAbbreviation}_verseTextChunk"' not in footnoteFreeTextHtml
                                        adjustedForeignTextHtml = getSubstitutedText( state, versionAbbreviation, sourceRef, footnoteFreeTextHtml.replace( f'<span class="{versionAbbreviation}_verseTextChunk">', f'<span class="{versionAbbreviation}_trans">') )
                                        if footnotesHtml:
                                            translatedFootnotesHtml = removeDuplicateFNids( sourceRef, f'{footnotesHtml}__JOIN__{getSubstitutedText( state, versionAbbreviation, sourceRef, footnotesHtml.replace(f' id="footnotes{versionAbbreviation}"',''), kind="footnotes" )}' ).split( '__JOIN__' )[1]
                                            if state.DO_SPELL_CHECKS_FLAG:
                                                translatedFootnotesHtml = spellCheckAndMarkHTMLText( versionAbbreviation, sourceRef, translatedFootnotesHtml, footnotesHtml, state ) # Puts spans around mispellings
                                    if adjustedForeignTextHtml and adjustedForeignTextHtml != textHtml: # only show it if it changed
                                        if state.DO_SPELL_CHECKS_FLAG:
                                            adjustedForeignTextHtml = spellCheckAndMarkHTMLText( versionAbbreviation, sourceRef, adjustedForeignTextHtml, footnoteFreeTextHtml, state ) # Puts spans around mispellings
                                        secondaryLineHtml = formatParallelVerseSecondaryLine( adjustedForeignTextHtml )
                                        # No longer true since we're now using getFullText (even for basicOnly), e.g., we may have id fields included in a bookHeader div
                                        # assert '</p>' not in textHtml
                                        if '<div ' in textHtml: # it might have had footnotes in a <div>, but we want the transliteration BEFORE the footnotes
                                            assert '</div>' in textHtml
                                            textHtml = textHtml.replace( '<hr', f'{secondaryLineHtml}<hr' ) \
                                                        if '<hr ' in textHtml else f'{textHtml}{secondaryLineHtml}'
                                        else: # no <div>s so should be ok to add a span
                                            assert '</div>' not in textHtml
                                            textHtml = f'{textHtml}{secondaryLineHtml}'
                                elif versionAbbreviation == 'SR-GNT':
                                    SRtranscription = grammaticalKeysHtmlList = None
                                    if sourceC!='-1' and sourceV!='0' and textHtml:
                                        # print( f"{parRef} SR-GNT {verseEntryList=} {textHtml=} {footnoteFreeTextHtml=}" )
                                        # for verseEntry in verseEntryList: print( f"  {verseEntry=}")
                                        # if '<' in textHtml or '>' in textHtml or '=' in textHtml or '"' in textHtml:
                                        #     if '<br>' not in textHtml: # Some verses have a sentence break
                                        #         print( f"\nunexpected fields in SR-GNT textHtml {parRef} {textHtml}" ); assert False, "We want to stop here"
                                        # assert textHtml.startswith( '<span class="SR-GNT_verseTextChunk">' )
                                        # assert textHtml.endswith( '</span>' )
                                        # textHtml = textHtml[36:-7]
                                        # if 'span' in textHtml: # This can happen if a verse has a paragraph break in the middle of it
                                        #     textHtml = textHtml.replace( '<span class="SR-GNT_verseTextChunk">', '' ).replace( '</span>', '' )
                                        # assert 'span' not in textHtml
                                        textHtml, grammaticalKeysHtmlList = brightenSRGNT( sourceBBB, sourceC, sourceV, textHtml, verseEntryList, state )
                                        # textHtml = f'<span class="SR-GNT_verseTextChunk">{textHtml}</span>'
                                        # assert checkHtml( f'footnoteFreeTextHtml {parRef}', footnoteFreeTextHtml, segmentOnly=True )
                                        # assert footnoteFreeTextHtml.startswith( '<span class="SR-GNT_verseTextChunk">' ), f"{versionAbbreviation} {parRef} {footnoteFreeTextHtml=}"
                                        # assert footnoteFreeTextHtml.endswith( '</span>' )
                                        # footnoteFreeTextHtml = footnoteFreeTextHtml[36:-7]
                                        # assert 'class="SR-GNT_verseTextChunk"' not in footnoteFreeTextHtml
                                        footnoteFreeTextHtml, _grammaticalKeysHtmlList = brightenSRGNT( sourceBBB, sourceC, sourceV, footnoteFreeTextHtml, verseEntryList, state )
                                        SRtranscription = transliterate_Greek( footnoteFreeTextHtml.replace( '<span class="SR-GNT_verseTextChunk">', '<span class="SR-GNT_trans">') ) # Colourisation and nomina sacra gets carried through
                                        if 'Ah' in SRtranscription or ' ah' in SRtranscription or SRtranscription.startswith('ah') \
                                        or 'Eh' in SRtranscription or ' eh' in SRtranscription or SRtranscription.startswith('eh') \
                                        or 'Oh' in SRtranscription or ' oh' in SRtranscription or SRtranscription.startswith('oh') \
                                        or 'Uh' in SRtranscription or ' uh' in SRtranscription or SRtranscription.startswith('uh'):
                                            raise ValueError( f"Bad Greek transcription for {versionAbbreviation} {sourceRef} {SRtranscription=} from '{textHtml}'" )
                                    # Add an extra link to the CNTR collation page
                                    collationHref = f'https://GreekCNTR.org/collation/?v={CNTR_BOOK_ID_MAP[sourceBBB]}{sourceC.zfill(3)}{sourceV.zfill(3)}'
                                    try:
                                        # NOTE: We close the previous paragraph, but leave the key paragraph open
                                        keysHtml = f'''</p><!--?-->\n<p class="key"><b>Key</b>: <button type="button" id="coloursButton" title="Hide grammatical colours above" onclick="hide_show_colours()">C</button> {', '.join(grammaticalKeysHtmlList)}.
    <br><small>Note: Automatic aligning of the <em>OET-RV</em> to the <em>LV</em> is done by some temporary software, hence the <em>RV</em> alignments are incomplete (and may occasionally be wrong).</small>'''
                                    except (UnboundLocalError, TypeError): # grammaticalKeysHtmlList
                                        keysHtml = ''
                                    if textHtml:
                                        textHtml = f'{textHtml} <a title="Go to the GreekCNTR collation page" href="{collationHref}">‡</a>'
                                    if SRtranscription:
                                        textHtml = f'{textHtml}{formatParallelVerseSecondaryLine(SRtranscription)}'
                                    textHtml = f'{textHtml}{keysHtml}'

                                elif versionAbbreviation in ('UGNT','SBL-GNT','RP-GNT','TC-GNT','BrLXX'):
                                    grkTranscription = None
                                    if sourceC!='-1' and sourceV!='0' and textHtml:
                                        # print( f"{footnoteFreeTextHtml=}" )
                                        # assert footnoteFreeTextHtml.startswith( f'<span class="{versionAbbreviation}_verseTextChunk">' ), f"{versionAbbreviation} {parRef} {footnoteFreeTextHtml=}"
                                        # assert footnoteFreeTextHtml.endswith( '</span>' )
                                        # footnoteFreeTextHtml = footnoteFreeTextHtml[30+len(versionAbbreviation):-7]
                                        # assert f'class="{versionAbbreviation}_verseTextChunk"' not in footnoteFreeTextHtml, f"{footnoteFreeTextHtml=}"
                                        grkTranscription = transliterate_Greek(footnoteFreeTextHtml.replace( f'<span class="{versionAbbreviation}_verseTextChunk">', f'<span class="{versionAbbreviation}_trans">'))
                                        if 'Ah' in grkTranscription or ' ah' in grkTranscription or grkTranscription.startswith('ah') \
                                        or 'Eh' in grkTranscription or ' eh' in grkTranscription or grkTranscription.startswith('eh') \
                                        or 'Oh' in grkTranscription or ' oh' in grkTranscription or grkTranscription.startswith('oh') \
                                        or 'Uh' in grkTranscription or ' uh' in grkTranscription or grkTranscription.startswith('uh'):
                                            raise ValueError( f"Bad Greek transcription for {versionAbbreviation} {sourceRef} {grkTranscription=} from '{textHtml}'" )
                                    if grkTranscription:
                                        secondaryLineHtml = formatParallelVerseSecondaryLine( grkTranscription )
                                        # No longer true since we're now using getFullText (even for basicOnly), e.g., we may have id fields included in a bookHeader div
                                        # assert '</p>' not in textHtml, f"Parallel verse {versionAbbreviation} {parRef} {textHtml=} {transcription=}"
                                        if '<div ' in textHtml: # it might have had footnotes in a <div>, but we want the transliteration BEFORE the footnotes
                                            assert '</div>' in textHtml
                                            textHtml = textHtml.replace( '<hr', f'{secondaryLineHtml}<hr' ) \
                                                        if '<hr ' in textHtml else f'{textHtml}{secondaryLineHtml}'
                                        else: # no <div>s so should be ok to add a span
                                            assert '</div>' not in textHtml
                                            textHtml = f'{textHtml}{secondaryLineHtml}'
                                elif versionAbbreviation == 'UHB':
                                    if sourceBBB=='PSA' and 'class="d"' in textHtml:
                                        # There's no special formatting in the original Hebrew, so we don't want it here either
                                        # print( f"\nWas UHB PSA {C} d {textHtml=}" )
                                        dIx = textHtml.index( '<span class="d">')
                                        firstVaIx = textHtml.index( '<span class="va">', dIx+15 )
                                        spanIx1 = textHtml.index( '</span>', firstVaIx+15 ) # Should be the closing "va" span
                                        va1 = textHtml[firstVaIx+17:spanIx1]
                                        # print( f"   {va1=}")
                                        assert va1 == '1'
                                        # while textHtml.find( '<span class="va">', lastVaIx+5 ) != -1: # There can be up to three va's
                                        #     lastVaIx = textHtml.index( '<span class="va">', lastVaIx+5 )
                                        # spanIxN = textHtml.index( '</span>', lastVaIx ) # Should be the last closing "va" span
                                        # NOTE: The va end spans ARE NOT FOLLOWED BY NEWLINE, only the d span is
                                        if '</span>\n' not in textHtml and textHtml.endswith( '</span>'): # No final newline with Rust code -- WHY???
                                            spanEndDIx = len(textHtml) - 7
                                        else:
                                            spanEndDIx = textHtml.index( '</span>\n', spanIx1+7 ) # Should be the closing "d" span
                                        textHtml = f'{textHtml[:dIx]}{textHtml[dIx+16:spanEndDIx]}{textHtml[spanEndDIx+7:]}'
                                        # print( f"Now {textHtml=}" )
                                        # assert textHtml.count( 'class="va"' ) == textHtml.count( '</span>' ), f"{parRef} {textHtml=}" # Not true if there's a footnote caller
                                        # if C=='51': assert False, "We want to stop here"
                                    # print( f"{versionAbbreviation} {parRef} {textHtml=}")
                                    # assert checkHtml( f'brightenedUHB0 {parRef}', textHtml, segmentOnly=True )
                                    uhbTranscription = grammaticalKeysHtmlList = None
                                    if sourceC!='-1' and sourceV!='0' and textHtml:
                                        # print( f"{V=} {parRef} UHB {verseEntryList=} {textHtml=} {footnoteFreeTextHtml=}" )
                                        # NOTE: This code only works if there's no internal spans (due to internal paragraph breaks, etc.)
                                        # assert textHtml.startswith( '<span class="UHB_verseTextChunk">' ), f""
                                        # assert textHtml.endswith( '</span>' )
                                        # textHtml = textHtml[33:-7]
                                        # # if 'class="UHB_verseTextChunk"' in textHtml: # This can happen if a verse has a paragraph break in the middle of it
                                        # #     textHtml = textHtml.replace( '<span class="UHB_verseTextChunk">', '' ).replace( '</span>', '' )
                                        # # print( f"  Now {textHtml=}" )
                                        # assert 'class="UHB_verseTextChunk"' not in textHtml
                                        textHtml, grammaticalKeysHtmlList = brightenUHB( sourceBBB, sourceC, sourceV, textHtml, verseEntryList, state )
                                        # textHtml = f'<span class="UHB_verseTextChunk">{textHtml}</span>'
                                        # assert checkHtml( f'brightenedUHB1 {parRef}', textHtml, segmentOnly=True )
                                        # print( f"{parRef} {footnoteFreeTextHtml=}" )
                                        # assert checkHtml( f'footnoteFreeTextHtml {parRef}', footnoteFreeTextHtml, segmentOnly=True )
                                        # assert footnoteFreeTextHtml.startswith( '<span class="UHB_verseTextChunk">' ), f"{versionAbbreviation} {parRef} {footnoteFreeTextHtml=}"
                                        # assert footnoteFreeTextHtml.endswith( '</span>' )
                                        # footnoteFreeTextHtml = footnoteFreeTextHtml[33:-7]
                                        # assert 'class="UHB_verseTextChunk"' not in footnoteFreeTextHtml
                                        footnoteFreeTextHtml, _grammaticalKeysHtmlList = brightenUHB( sourceBBB, sourceC, sourceV, footnoteFreeTextHtml, verseEntryList, state )
                                        uhbTranscription = transliterate_Hebrew(footnoteFreeTextHtml.replace( '<span class="UHB_verseTextChunk">', '<span class="UHB_trans">')).replace( 'yəhvāh', 'yhwh' ).replace( 'ə', '<small>ə</small>' )
                                        if uhbTranscription.endswith( '.ş' ):
                                            uhbTranscription = uhbTranscription[:-1] # Drop the final discourse mark
                                        assert checkHtml( f'uhbTranscription {sourceRef}', uhbTranscription, segmentOnly=True )
                                        # if C=='2': assert False, "We want to stop here"
                                    collationHref = f'https://hb.OpenScriptures.org/structure/OshbVerse/index.html?b={bos_books_codes_py.bos_to_osis_book_code(sourceBBB)}&c={sourceC}&v={sourceV}'
                                    keysHtml = ''
                                    if sourceC!='-1' and sourceV!='0':
                                        # OET rows are coloured independently of UHB word alignment.
                                        # Describe every Hebrew colour already displayed above the key.
                                        displayedClasses = {name for classes in re.findall(r'\bclass="([^"]*)"', f'{parallelHtml}{textHtml}')
                                                            for name in classes.split()}
                                        grammaticalKeysHtmlList = [keyHtml for name, keyHtml in HEBREW_CASE_CLASS_KEY_DICT.items()
                                                                   if name in displayedClasses]
                                        if grammaticalKeysHtmlList:
                                            keysHtml = f'''</p><!--?-->\n<p class="key"><b>Key</b>: <button type="button" id="coloursButton" title="Hide grammatical colours above" onclick="hide_show_colours()">C</button> {', '.join(grammaticalKeysHtmlList)}.
    <br><small>Note: Automatic aligning of the OET-RV to the LV is done by some temporary software, hence the OET-RV alignments are incomplete (and may occasionally be wrong).</small>'''
                                    textHtml = f'{textHtml} <a title="Go to the OSHB verse page" href="{collationHref}">‡</a>'
                                    if uhbTranscription:
                                        if sourceRef == 'JOS_16:0': assert False, "We want to stop here"
                                        textHtml = f'{textHtml}{formatParallelVerseSecondaryLine(uhbTranscription)}'
                                    textHtml = f'{textHtml}{keysHtml}'
                                    # assert checkHtml( f'brightenedUHB2 {parRef}', textHtml, segmentOnly=True )

                                if textHtml:
                                    assert checkHtml( f'Parallel textHtml {versionAbbreviation} {sourceRef}', textHtml, segmentOnly=True )
                                    # if parRef in ancientRefsToPrint: print( f"aaaa {versionAbbreviation} {parRef} Got {textHtml=}" )
                                    assert not textHtml.endswith( '\n' ), f"{versionAbbreviation} {sourceRef} {textHtml[-30:]=}"
                                    if sourceV != '0': # Introductions can have more bits (and so too for the modified/updated bits) than individual verses
                                        if versionAbbreviation != 'OEB': # their Ezekiel is really messed up
                                            assert textHtml.count( '_verseTextChunk"' ) <= (2+textHtml.count('¶')+textHtml.count('§')+textHtml.count('⇔')+textHtml.count('•')), f"{versionAbbreviation} {sourceRef} {textHtml=}"
                                        assert textHtml.count( '_mod"' ) <= (2+textHtml.count('¶')+textHtml.count('§')+textHtml.count('⇔')+textHtml.count('•')), f"{versionAbbreviation} {sourceRef} {textHtml=}"
                                    assert textHtml.count( '_trans"' ) < (2+textHtml.count('¶')+textHtml.count('§')+textHtml.count('⇔')+textHtml.count('•')), f"{versionAbbreviation} {sourceRef} {textHtml=}"
                                    # NOTE: textHtml might have footnotes in a div -- in that case we need special handling because can't put a <div> in a <p> below
                                    # assert textHtml.count('<span class="ul">_</span>HNcbsa') < 2, f'''Here3 ({textHtml.count('<span class="ul">_</span>HNcbsa')}) {textHtml=}'''
                                    if versionAbbreviation in ('UGNT','SBL-GNT','RP-GNT','TC-GNT') \
                                    and versionAbbreviation in greekWords and 'SR-GNT' in greekWords and greekWords[versionAbbreviation]!=greekWords['SR-GNT']:
                                        # Here we colour the workname to show critical GNT texts that differ in someway from the SR-GNT
                                        # print( f"\n{versionAbbreviation}\n{versionAbbreviation}='{greekWords[versionAbbreviation]}'\nSR-GNT='{greekWords['SR-GNT']}'" )
                                        if greekWords[f'{versionAbbreviation}_NoPunct'] == greekWords['SR-GNT_NoPunct']:
                                            spanClassName = 'wrkNameDiffPunct'
                                        elif greekWords[f'{versionAbbreviation}_NoAccents'] == greekWords['SR-GNT_NoAccents']:
                                            spanClassName = 'wrkNameDiffAccents'
                                        else:
                                            spanClassName = 'wrkNameDiffText'
                                            # Now try to mark the first place where the Greek text differs from the SR-GNT
                                            srWords, versionWords = greekWords['SR-GNT_NoAccents'].split(), greekWords[f'{versionAbbreviation}_NoAccents'].split()
                                            for jj, versionWord in enumerate( versionWords ):
                                                try:
                                                    if versionWord != srWords[jj]:
                                                        fullVersionWord = greekWords[versionAbbreviation].split()[jj]
                                                        # print( f"{versionAbbreviation} {parRef} {jj} {fullVersionWord=} {textHtml=}" )
                                                        if textHtml.count( fullVersionWord ) == 1: # easy case -- no ambiguity
                                                            textHtml = textHtml.replace( fullVersionWord, f'<span class="diffGrkWord" title="First word different from SR-GNT">{fullVersionWord}</span>', 1 )
                                                        else: # oh, more work coz the desired word occurs multiple times
                                                            # print( f"\n{versionAbbreviation} {parRef} {jj} {fullVersionWord=} HAVE MULTIPLE IN {textHtml=}" )
                                                            textHtml = textHtml.lstrip()
                                                            for possiblePrefix in ('¶\u202f','§\u202f','\u2002⇔\u202f','⇔\u202f'):
                                                                textHtml = textHtml.removeprefix( possiblePrefix )
                                                            startStr = f'<span class="{versionAbbreviation}_verseTextChunk">'
                                                            assert textHtml.startswith( startStr ) \
                                                                or (versionAbbreviation=='TC-GNT' and textHtml.startswith( f'\n{startStr}' )), \
                                                                    f"{versionAbbreviation} {sourceRef} {startStr=} {textHtml=}" # \b \m causes a \n it seems TODO: Check this out
                                                            if 'fn' not in textHtml: # Messes things up -- there's lots in the TC-GNT
                                                                textHtmlWordList = (textHtml.replace( '<span class="wj">', '' ) if versionAbbreviation=='TC-GNT' else textHtml)[len(startStr):].split( ' ' )
                                                                if versionAbbreviation not in ('TC-GNT','RP-GNT') or sourceRef not in ('CO2_10:4','PE1_3:10'): # not sure what's with '-</span><br>\u2003\u2003\u2003' there
                                                                    assert textHtmlWordList[jj] == fullVersionWord, f"{versionAbbreviation} {sourceRef} {fullVersionWord=} {jj=} {textHtmlWordList[jj]=} from {textHtmlWordList=}"
                                                                indexOfDesiredWord = len(startStr) + sum(len(s) for s in textHtmlWordList[:jj]) + jj # For the spaces
                                                                textHtml = f'{textHtml[:indexOfDesiredWord]}{textHtml[indexOfDesiredWord:].replace( fullVersionWord, f'<span class="diffGrkWord" title="First word different from SR-GNT">{fullVersionWord}</span>', 1 )}'
                                                        break # Only highlight a maximum of one word
                                                except IndexError: break #
                                        greekVersionKeysHtmlSet.add( spanClassName )
                                        versionNameLink = preferredReadingHref(BBBLevel, versionAbbreviation, sourceBBB, sourceC, sourceV, state)
                                        if '<div ' in textHtml: # it might be a book intro or footnotes -- we can't put a <div> INSIDE a <p>, so we append it instead
                                            assert '</div>' in textHtml
                                            vHtml = f'''<p id="{versionAbbreviation}" class="parallelVerse"><span class="{spanClassName}"><a title="View {state.BibleNames[versionAbbreviation]} {'details' if versionAbbreviation in state.versionsWithoutTheirOwnPages else 'passage'}" href="{versionNameLink}">{versionAbbreviation}</a></span></p>{textHtml}''' # .replace('<hr','</p><hr')
                                        else: # no <div>s so should be ok to put inside a paragraph
                                            assert '</div>' not in textHtml
                                            vHtml = f'''<p id="{versionAbbreviation}" class="parallelVerse"><span class="{spanClassName}"><a title="View {state.BibleNames[versionAbbreviation]} {'details' if versionAbbreviation in state.versionsWithoutTheirOwnPages else 'passage'}" href="{versionNameLink}">{versionAbbreviation}</a></span> {textHtml}</p>'''
                                    elif versionAbbreviation=='OET-RV':
                                        if obiHtml := getOpenBibleImages( BBBLevel, 'verse', sourceBBB, sourceC, sourceV, None, None, state.preloadedBibles['OET-RV'], state ):
                                            textHtml = f'{obiHtml}\n{textHtml}'
                                            state.versesWithImages[sourceBBB].append( (sourceC,sourceV) )

                                        # Label it as 'OET (OET-RV) and slip in id's for CV (so footnote returns work) and also for C and V (just in case). Also ensure both 'OET-RV' and 'OET' work as # ids on the URL
                                        sectionNumber = findSectionNumber( 'OET-RV', sourceBBB, sourceC, sourceV, state )
                                        if sourceBBB in BOOKLIST_66:
                                            assert sectionNumber is not None, f"Bad OET-RV parallel verse section {sourceBBB} {sourceC} {sourceV}"
                                        elif sectionNumber is None:
                                            (logging.critical if isOT or isNT else logging.warning)( f"Bad OET-RV parallel verse section {sourceBBB} {sourceC} {sourceV}" )
                                        if '<div ' in textHtml: # it might be a book intro or footnotes -- we can't put a <div> INSIDE a <p>, so we append it instead
                                            assert '</div>' in textHtml
                                            vHtml = f'''<p id="{versionAbbreviation}" class="parallelVerse"><span id="OET"></span><span id="C{sourceC}V{sourceV}" class="wrkName"><a id="C{sourceC}" title="View {state.BibleNames['OET']} section (side-by-side versions)" href="{'../'*BBBLevel}OET/bySec/{sourceBBB}_S{sectionNumber}.htm#V{sourceV}">OET</a> <small>(<a id="V{sourceV}" title="View {state.BibleNames['OET-RV']} section (by itself)" href="{'../'*BBBLevel}OET-RV/bySec/{sourceBBB}_S{sectionNumber}.htm#V{sourceV}">OET-RV</a>)</small></span>{'' if textHtml.startswith('<p ') or textHtml.startswith('<div') else ' '}{textHtml.replace('<div','</p><div',1)}'''
                                        else: # no <div>s so should be ok to put inside a paragraph
                                            assert '</div>' not in textHtml
                                            vHtml = f'''<p id="{versionAbbreviation}" class="parallelVerse"><span id="OET"></span><span id="C{sourceC}V{sourceV}" class="wrkName"><a id="C{sourceC}" title="View {state.BibleNames['OET']} section (side-by-side versions)" href="{'../'*BBBLevel}OET/bySec/{sourceBBB}_S{sectionNumber}.htm#V{sourceV}">OET</a> <small>(<a id="V{sourceV}" title="View {state.BibleNames['OET-RV']} section (by itself)" href="{'../'*BBBLevel}OET-RV/bySec/{sourceBBB}_S{sectionNumber}.htm#V{sourceV}">OET-RV</a>)</small></span> {textHtml}</p>'''
                                    elif versionAbbreviation=='Wycl': # Just add a bit about it being translated from the Latin (not the Greek)
                                        versionNameLink = preferredReadingHref(BBBLevel, versionAbbreviation, sourceBBB, sourceC, sourceV, state)
                                        assert '<div' not in textHtml, f"{versionAbbreviation} {sourceRef} {textHtml=}"
                                        vHtml = f'''<p id="{versionAbbreviation}" class="parallelVerse"><span class="wrkName"><a title="View {state.BibleNames[versionAbbreviation]} {'details' if versionAbbreviation in state.versionsWithoutTheirOwnPages else 'chapter (translated from the Latin)'}" href="{versionNameLink}">{versionAbbreviation}</a></span> {textHtml}</p>'''
                                    else: # for all the others
                                        versionNameLink = preferredReadingHref(BBBLevel, versionAbbreviation, sourceBBB, sourceC, sourceV, state)
                                        if textHtml.startswith( "(Same as " ):
                                            assert versionAbbreviation in SECOND_PAIRED_VERSIONS
                                            versionAbbreviation1 = FIRST_PAIRED_VERSIONS[SECOND_PAIRED_VERSIONS.index(versionAbbreviation)]
                                            versionNameLink1 = f'''{'../'*BBBLevel}{versionAbbreviation1}/details.htm#Top''' if versionAbbreviation1 in state.versionsWithoutTheirOwnPages else f'''{'../'*BBBLevel}{versionAbbreviation1}/byC/{sourceBBB}_{sourceAdjC}.htm#V{sourceV}'''
                                            if footnotesHtmlSaved:
                                                if footnotesHtml == footnotesHtmlSaved.replace( versionAbbreviation1, versionAbbreviation ): # Both versions with footnotes are identical, so combine into one line
                                                    # footnotesHtml = '' # No need to repeat these either
                                                    # textHtml = textHtml.replace( 'above)', 'above including footnotes)' )
                                                    parallelHtml = parallelHtml.replace( f'''<span class="wrkName"><a title="View {state.BibleNames[versionAbbreviation1]} {'details' if versionAbbreviation1 in state.versionsWithoutTheirOwnPages else 'passage'}" href="{versionNameLink1}">{versionAbbreviation1}</a></span>''',
                                                                                    f'''<span class="wrkName"><a title="View {state.BibleNames[versionAbbreviation1]} {'details' if versionAbbreviation1 in state.versionsWithoutTheirOwnPages else 'passage'}" href="{versionNameLink1}">{versionAbbreviation1}</a></span> & <span id="{versionAbbreviation}" class="wrkName"><a title="View {state.BibleNames[versionAbbreviation]} {'details' if versionAbbreviation in state.versionsWithoutTheirOwnPages else 'passage'}" href="{versionNameLink}">{versionAbbreviation}</a></span>''' )
                                                    continue # Nothing else to add for (this identical verse for) this version
                                                # "closeVerse" class writes WMBB/WMB text on top of WEBBE/WEB footnotes -- probably should be fixed in CSS, but not sure how so will fix it here
                                                vHtml = f'''<p id="{versionAbbreviation}" class="parallelVerse"><span class="wrkName"><a title="View {state.BibleNames[versionAbbreviation]} {'details' if versionAbbreviation in state.versionsWithoutTheirOwnPages else 'passage'}" href="{versionNameLink}">{versionAbbreviation}</a></span> {textHtml}</p>'''
                                            else: # Both versions (without footnotes) are identical, so combine into one line
                                                # vHtml = f'''<p id="{versionAbbreviation}" class="closeVerse"><span class="wrkName"><a title="View {state.BibleNames[versionAbbreviation]} {'details' if versionAbbreviation in state.versionsWithoutTheirOwnPages else 'passage'}" href="{versionNameLink}">{versionAbbreviation}</a></span> {textHtml}</p>'''
                                                parallelHtml = parallelHtml.replace( f'''<span class="wrkName"><a title="View {state.BibleNames[versionAbbreviation1]} {'details' if versionAbbreviation1 in state.versionsWithoutTheirOwnPages else 'passage'}" href="{versionNameLink1}">{versionAbbreviation1}</a></span>''',
                                                                                    f'''<span class="wrkName"><a title="View {state.BibleNames[versionAbbreviation1]} {'details' if versionAbbreviation1 in state.versionsWithoutTheirOwnPages else 'passage'}" href="{versionNameLink1}">{versionAbbreviation1}</a></span> & <span id="{versionAbbreviation}" class="wrkName"><a title="View {state.BibleNames[versionAbbreviation]} {'details' if versionAbbreviation in state.versionsWithoutTheirOwnPages else 'passage'}" href="{versionNameLink}">{versionAbbreviation}</a></span>''' )
                                                continue # Nothing else to add for (this identical verse for) this version
                                        elif '<div ' in textHtml: # it might be a book intro XXXor footnotesXXX wrong it seems
                                            assert '</div>' in textHtml
                                            assert sourceChapter == -1 # Book intro
                                            # print( f"{parRef} {versionAbbreviation} {textHtml[textHtml.index('<div'):]}")
                                            vHtml = f'''<p id="{versionAbbreviation}" class="parallelVerse"><span class="wrkName"><a title="View {state.BibleNames[versionAbbreviation]} {'details' if versionAbbreviation in state.versionsWithoutTheirOwnPages else 'passage'}" href="{versionNameLink}">{versionAbbreviation}</a></span></p>{textHtml}''' # .replace('<hr','</p><hr')
                                        else: # no <div>s so should be ok to put inside a paragraph
                                            assert '</div>' not in textHtml
                                            vHtml = f'''<p id="{versionAbbreviation}" class="{'closeVerse' if versionAbbreviation in ('UST','MSB','BLB','WMBB','KJB-1611')
                                                                                        else 'parallelVerse'}"><span class="wrkName"><a title="View {state.BibleNames[versionAbbreviation]} {'details' if versionAbbreviation in state.versionsWithoutTheirOwnPages else 'passage'}" href="{versionNameLink}">{versionAbbreviation}</a></span> {textHtml}</p>'''
                                    # Now append the footnotes (if any) for this version
                                    vHtml = f'{vHtml}{footnotesHtml}'
                                    if translatedFootnotesHtml and translatedFootnotesHtml!=footnotesHtml: # can happen with ClVg
                                        vHtml = f'{vHtml}{translatedFootnotesHtml}'

                                else: # no textHtml -- can include verses that are not in the OET-LV
                                    # if parRef in ancientRefsToPrint: print( f"zzzz {versionAbbreviation} {parRef} No textHtml" )
                                    if sourceChapter==-1 or sourceVerse==0: # For these edge cases, we don't want the version abbreviation appearing
                                        vHtml = ''
                                    else:
                                        vHtml = f'''<p id="{versionAbbreviation}" class="parallelVerse"><span class="wrkName"><a title="View {state.BibleNames[versionAbbreviation]} {'details' if versionAbbreviation in state.versionsWithoutTheirOwnPages else 'passage'}" href="{versionNameLink}">{versionAbbreviation}</a></span> <a title="Go to missing verses pages" href="{'../'*BBBLevel}OET/missingVerses.htm">◘</a></p>'''

                                if versionAbbreviation=='TC-GNT': # the final one that we display, so show the key to the colours
                                    greekVersionKeysHtmlList = []
                                    if 'wrkNameDiffPunct' in greekVersionKeysHtmlSet: greekVersionKeysHtmlList.append( '<span class="wrkNameDiffPunct">yellow</span>:punctuation differs' )
                                    if 'wrkNameDiffAccents' in greekVersionKeysHtmlSet: greekVersionKeysHtmlList.append( '<span class="wrkNameDiffAccents">orange</span>:accents differ' )
                                    if 'wrkNameDiffText' in greekVersionKeysHtmlSet: greekVersionKeysHtmlList.append( '<span class="wrkNameDiffText">red</span>:words differ' )
                                    if greekVersionKeysHtmlList:
                                        vHtml = f'''{vHtml}<p class="key"><b>Key for above GNTs</b>: {', '.join(greekVersionKeysHtmlList)} (from our <a href="#SR-GNT"><b>SR-GNT</b></a> base).</p>'''

                            except UntranslatedVerseError:
                                NEVER_GETS_HERE # TODO: Why not???
                                assert textHtml == '◙'
                                assert versionAbbreviation == 'OET-RV'
                                assert sourceBBB in thisBible
                                # Label it as 'OET (OET-RV) and slip in id's for CV (so footnote returns work) and also for C and V (just in case)
                                # if BBB in thisBible:
                                # print( f"No verse inB OET-RV {BBB} in {thisBible}"); assert False, "We want to stop here"
                                warningText = f'No OET-RV {ourTidyBBBwithNotes} {sourceC}:{sourceV} verse available'
                                sectionNumber = findSectionNumber( versionAbbreviation, sourceBBB, sourceC, sourceV, state )
                                assert sectionNumber is not None, f"Bad OET-RV untranslated verse section {sourceBBB} {sourceC} {sourceV}"
                                vHtml = f'''<p id="OET-RV" class="parallelVerse"><span id="C{sourceC}V{sourceV}" class="wrkName"><a id="C{sourceC}" title="{state.BibleNames['OET']}" href="{'../'*BBBLevel}OET/bySec/{sourceBBB}_S{sectionNumber}.htm#V{sourceV}">OET</a> <small>(<a id="V{sourceV}" title="View {state.BibleNames['OET-RV']} section (by itself)" href="{'../'*BBBLevel}OET-RV/bySec/{sourceBBB}_S{sectionNumber}.htm#V{sourceV}">OET-RV</a>)</small></span> <span class="noVerse"><small>{warningText}</small></span></p>'''
                                # else:
                                #     warningText = f'No OET-RV {ourTidyBBBwithNotes} book available'
                                #     vHtml = f'''<p id="OET-RV" class="parallelVerse"><span class="wrkName">OET-RV</span> <span class="noBook"><small>{warningText}</small></span></p>'''
                                logging.warning( warningText )

                            except KeyError:
                                # if parRef in ancientRefsToPrint: print( f"kkkk {versionAbbreviation} {parRef} Got KeyError" )
                                assert not textHtml, f"{versionAbbreviation} {sourceRef} {verseEntryList=} {textHtml=}"
                                if sourceChapter==-1 or sourceVerse==0:
                                    vHtml = ''
                                elif sourceBBB in thisBible:
                                    # print( f"No {c}:{v} verse in {versionAbbreviation} {BBB} in {thisBible}"); assert False, "We want to stop here"
                                    warningText = f'No {versionAbbreviation} {ourTidyBBBwithNotes} {sourceC}:{sourceV} verse available'
                                    versionNameLink = preferredReadingHref(BBBLevel, versionAbbreviation, sourceBBB, sourceC, sourceV, state)
                                    vHtml = f'''<p id="{versionAbbreviation}" class="parallelVerse"><span class="wrkName"><a title="{state.BibleNames[versionAbbreviation]}" href="{versionNameLink}">{versionAbbreviation}</a></span> <span class="noVerse"><small>{warningText}</small></span></p>'''
                                    logging.warning( warningText )
                                else:
                                    warningText = f'No {versionAbbreviation} {ourTidyBBBwithNotes} book available'
                                    vHtml = f'''<p id="{versionAbbreviation}" class="parallelVerse"><span class="wrkName">{versionAbbreviation}</span> <span class="noBook"><small>{warningText}</small></span></p>'''
                                    logging.warning( warningText )

                        if vHtml:
                            from searchSupplement import captureSupplement
                            captureSupplement(state, versionAbbreviation, (sourceBBB,sourceC,sourceV), vHtml,
                                f'par/{BBB}/{"Intro" if c==-1 else f"C{C}V{V}"}.htm#{versionAbbreviation}')
                            if BBB in state.OET_LV_DC_BOOK_LIST and dcGrammaticalColourKey(vHtml):
                                versionHasDraftColours = True
                            vHtml = versePortionHtml(vHtml, versionAbbreviation, (sourceBBB,sourceC,sourceV), (BBB,C,V), portionNumber, combinedLabel)
                            # dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"\n\n{pHtml=} {vHtml=}" )
                            assert checkHtml( f'Parallel vHtml {versionAbbreviation} {parRef}', vHtml, segmentOnly=True )
                            assert not vHtml.endswith( '\n' )
                            if versionAbbreviation in ('OET-RV','OET-LV'):
                                # if BBB=='NUM': print( f"{vHtml=}" )
                                assert '</p>' in vHtml[-45:], f"\n{vHtml[-45:]=}\n{vHtml=}" # e.g., 'lic.</p><!--class-->\n</div><!--bookIntro-->'
                                vHtml = rreplace( vHtml, '</p>', f'<a title="See design specs on OET main site" href="https://OpenEnglishTranslation.Bible/Design/{'Readers' if versionAbbreviation=='OET-RV' else 'Literal'}Version"><img src="{'../'*BBBLevel}OET-LogoMark-RGB-FullColor.png" alt="OET logo mark" height="15" style="float:right; margin-left:10px;"></a></p>''', 1 )
                            assert not parallelHtml.endswith( '\n' )
                            parallelHtml = f"{parallelHtml}{NEWLINE if parallelHtml else ''}{vHtml}"
                            try: assert checkHtml( f'Parallel parallelHtml {versionAbbreviation} {parRef}', parallelHtml, segmentOnly=True )
                            except AssertionError as ae: print( ae ) # Don't assert False, "We want to stop here" if the above check failed
                    if versionHasDraftColours:
                        # Move the insertion point past this version's complete mapped
                        # passage. Later uncoloured versions must not move the key.
                        parallelHtml = parallelHtml.replace(draftColourKeyMarker, '') + draftColourKeyMarker
                    if versionAbbreviation in state.versionComments \
                    and parRef in state.versionComments[versionAbbreviation]:
                        optionalTextSegment,comment = state.versionComments[versionAbbreviation][parRef]
                        from searchSupplement import captureNote
                        captureNote(state,'OBD-notes',(BBB,C,V),f'{versionAbbreviation}: {optionalTextSegment or ""} {comment}',sourceKey=versionAbbreviation)
                        parallelHtml = f'''{parallelHtml}{NEWLINE if parallelHtml else ''}<p id="OBD-note-{versionAbbreviation}" class="editorsNote"><b>OET editor’s note on {versionAbbreviation}</b>: {f"<i>{optionalTextSegment}</i>: " if optionalTextSegment else ''}{comment}</p>'''
                    try: assert checkHtml( f"End of parallel pass for {versionAbbreviation} {parRef}", parallelHtml.replace('<div class="hideables">\n',''), segmentOnly=True ) # hideables isn't ended yet
                    except AssertionError as ae: print( ae ) # Don't assert False, "We want to stop here" if the above check failed

                if referenceMaterialHtml: # Restricted builds may contain only the OET/source rows.
                    parallelHtml += f'{NEWLINE if parallelHtml else ""}{referenceMaterialHtml}'

                # Close the hideable div
                if state.UPDATE_ACTUAL_SITE_WHEN_BUILT_FLAG and not state.TEST_MODE_FLAG and not state.TEST_VERSIONS_ONLY:
                    assert doneHideablesDiv # Fails if no Bible versions were included that go in the hideable div
                if doneHideablesDiv:
                    parallelHtml = f'{parallelHtml}\n</div><!--end of hideables-->'

                if draftColourKeyMarker in parallelHtml:
                    parallelHtml = parallelHtml.replace(draftColourKeyMarker, '\n'+dcGrammaticalColourKey(parallelHtml))

                if c == -1: # Handle Tyndale book intro summaries and book intros
                    if tbisHtml := formatTyndaleBookIntro( 'TBIS', BBBLevel, BBB, 'parallelVerse', state ):
                        from searchSupplement import captureNote
                        captureNote(state,'TBIS',(BBB,C,V),tbisHtml)
                        tbisHtml = f'''<div id="TBIS" class="parallelTBI"><a title="Go to TSN copyright page" href="{'../'*BBBLevel}TSN/details.htm#Top">TBIS</a> <b>Tyndale Book Intro Summary</b>: {tbisHtml}</div><!--end of TBI-->'''
                        parallelHtml = f"{parallelHtml}{NEWLINE if parallelHtml else ''}{tbisHtml}"
                    if tbiHtml := formatTyndaleBookIntro( 'TBI', BBBLevel, BBB, 'parallelVerse', state ):
                        from searchSupplement import captureNote
                        captureNote(state,'TBI',(BBB,C,V),tbiHtml)
                        tbiHtml = f'''<div id="TBI" class="parallelTBI"><a title="Go to TSN copyright page" href="{'../'*BBBLevel}TSN/details.htm#Top">TBI</a> <b>Tyndale Book Intro</b>: {tbiHtml}</div><!--end of TBI-->'''
                        parallelHtml = f"{parallelHtml}{NEWLINE if parallelHtml else ''}{tbiHtml}"

                if BBB == 'PSA' and c>=0: # Provide a link to Scriptura Psalms Layer-by-Layer
                    plblHtml = f'''See the Scriptura Psalm Layer-by-Layer <a href="https://psalms.scriptura.org/w/Psalm_Overview_{C}">analysis overview</a>.
<br>  <small>See the Scriptura Psalm Layer-by-Layer <a href="https://psalms.scriptura.org/w/Psalm_{C}_Verse-by-Verse#v._{V}">analysis for this verse</a> (but that link requires making an account there)</small>.'''
                    plblHtml = f'''<div id="PLBL" class="parallelPLBL"><a title="Go to PLBL copyright page" href="{'../'*BBBLevel}PLBL/details.htm#Top">PLBL</a> <b>Psalms Layer-by-Layer</b>: {plblHtml}</div><!--end of PLBL-->'''
                    parallelHtml = f'{parallelHtml}{NEWLINE if parallelHtml else ""}<hr style="width:50%;margin-left:0;margin-top: 0.3em">\n{plblHtml}'

                if isOT and c>=1: # Provide a link to Hebrew accents and phrasing pages
                    hapBkName = ('Song%20of%20Songs' if BBB == 'SNG' else
                                 bos_books_codes_py.get_english_name_list_nr( BBB )[0].replace(' ', ''))
                    hapBkAbbrev = 'Sng' if BBB == 'SNG' else hapBkName[:3]
                    hapHtml = f'''See Allan Johnson's <a href="https://Freely-Given.org/BibleOriginals/Hebrew/AccentsPhrasing/Files/{hapBkName}.html#{hapBkAbbrev}{C}:{V}">Hebrew accents and phrasing analysis</a>.'''
                    hapHtml = f'''<div id="HAP" class="parallelHAP"><a title="Go to HAP copyright page" href="{'../'*BBBLevel}HAP/details.htm#Top">HAP</a> <b>Hebrew accents and phrasing</b>: {hapHtml}</div><!--end of HAP-->'''
                    parallelHtml = f'{parallelHtml}{NEWLINE if parallelHtml else ""}<hr style="width:50%;margin-left:0;margin-top: 0.3em">\n{hapHtml}'

                # Handle Tyndale open study notes and theme notes
                if tsnHtml := formatTyndaleNotes( 'TOSN', BBBLevel, BBB, C, V, 'parallelVerse', state ):
                    from searchSupplement import captureNote
                    captureNote(state,'TOSN',(BBB,C,V),tsnHtml)
                    tsnHtml = f'''<div id="TSN" class="parallelTSN"><a title="Go to TOSN copyright page" href="{'../'*BBBLevel}TOSN/details.htm#Top">TSN</a> <b>Tyndale Study Notes</b>: {tsnHtml}</div><!--end of TSN-->'''
                    parallelHtml = f'{parallelHtml}{NEWLINE if parallelHtml else ""}<hr style="width:50%;margin-left:0;margin-top: 0.3em">\n{tsnHtml}'
                if ttnHtml := formatTyndaleNotes( 'TTN', BBBLevel, BBB, C, V, 'parallelVerse', state ):
                    from searchSupplement import captureNote
                    captureNote(state,'TTN',(BBB,C,V),ttnHtml)
                    ttnHtml = f'''<div id="TTN" class="parallelTTN"><a title="Go to TSN copyright page" href="{'../'*BBBLevel}TSN/details.htm#Top">TTN</a> <b>Tyndale Theme Notes</b>: {ttnHtml}</div><!--end of TTN-->'''
                    parallelHtml = f"{parallelHtml}{NEWLINE if parallelHtml else ''}{ttnHtml}"
                # Handle SIL open translation notes 'UTN'
                if sotnHtml := getFormattedSILOpenTranslationNotes( BBBLevel, BBB, C, V, 'parallelVerse', state ):
                    from searchSupplement import captureNote
                    captureNote(state,'SOTN',(BBB,C,V),sotnHtml)
                    sotnHtml = f'''<div id="SOTN" class="parallelSOTN"><a title="Go to SOTN copyright page" href="{'../'*BBBLevel}SOTN/details.htm#Top">SOTN</a> <b>SIL Open Translator’s Notes</b>: {sotnHtml}</div><!--end of SOTN-->'''
                    parallelHtml = f'{parallelHtml}{NEWLINE if parallelHtml else ""}<hr style="width:50%;margin-left:0;margin-top: 0.3em">\n{sotnHtml}'
                # Handle uW translation notes 'UTN'
                if utnHtml := formatUnfoldingWordTranslationNotes( BBBLevel, BBB, C, V, 'parallelVerse', state ):
                    from searchSupplement import captureNote
                    captureNote(state,'UTN',(BBB,C,V),utnHtml)
                    utnHtml = f'''<div id="UTN" class="parallelUTN"><a title="Go to UTN copyright page" href="{'../'*BBBLevel}UTN/details.htm#Top">UTN</a> <b>uW Translation Notes</b>: {utnHtml}</div><!--end of UTN-->'''
                    parallelHtml = f'{parallelHtml}{NEWLINE if parallelHtml else ""}<hr style="width:50%;margin-left:0;margin-top: 0.3em">\n{utnHtml}'

                # Handle UBS Hebrew Old Testament Text Project (HOTTP) text-critical notes
                if isOT and (hottpHtml := formatHOTTPNotes( BBBLevel, BBB, C, V, state )):
                    from searchSupplement import captureNote
                    captureNote(state,'HOTTP',(BBB,C,V),hottpHtml)
                    hottpHtml = f'''<div id="HOTTP" class="parallelHOTTP"><a title="Go to HOTTP copyright page" href="{'../'*BBBLevel}HOTTP/details.htm#Top">HOTTP</a> <b>UBS Hebrew Old Testament Text Project</b>: {hottpHtml}</div><!--end of HOTTP-->'''
                    parallelHtml = f'{parallelHtml}{NEWLINE if parallelHtml else ""}<hr style="width:50%;margin-left:0;margin-top: 0.3em">\n{hottpHtml}'

                # Handle BibleMapper maps and notes
                if bmmHtml := getBibleMapperMaps( BBBLevel, BBB, C, V, None, None, state.preloadedBibles['OET-RV'], state ):
                    from searchSupplement import captureNote
                    captureNote(state,'BMM',(BBB,C,V),bmmHtml)
                    bmmHtml = f'''<div id="BMM" class="parallelBMM"><a title="Go to BMM copyright page" href="{'../'*BBBLevel}BMM/details.htm#Top">BMM</a> <b><a href="https://BibleMapper.com" target="_blank" rel="noopener noreferrer">BibleMapper.com</a> Maps</b>: {bmmHtml}</div><!--end of BMM-->'''
                    parallelHtml = f'{parallelHtml}{NEWLINE if parallelHtml else ""}<hr style="width:50%;margin-left:0;margin-top: 0.3em">\n{bmmHtml}'

                filename = 'Intro.htm' if c==-1 else f'C{C}V{V}.htm'
                # filenames.append( filename )
                filepath = BBBFolder.joinpath( filename )
                top = makeTop(BBBLevel, None, 'parallelVerse', None, state, (BBB,C,V),
                        metadata=verseStudyMetadata('Parallel translations', BBB, c, v, chapterNotes=v == 0 and not hasVerseListPage),
                        canonicalPath=f'par/{BBB}/{filename}')
                if hasInterlinearPage:
                    top = top.replace( f'''href="{'../'*BBBLevel}ilr/"''', f'''href="{'../'*BBBLevel}ilr/{BBB}/C{C}V{V}.htm#Top"''')
                parallelHtml = f'''{top}<!--parallel verse page-->
{adjBBBLinksHtml}
{chapterLinksParagraph}
{vLinksPar}{NEWLINE if vLinksPar else ''}<h1>Parallel {ourTidyBBBwithNotes} {'Intro' if c==-1 else f'{C}:{V}'}</h1>{f'\n<p class="rem">Note: {state.PARALLEL_VERSE_PAGE_SINGLE_VERSE_HTML_TEXT} {state.OETS_UNFINISHED_WARNING_HTML_TEXT}</p>' if c>-1 and v>0 else ''}
{navLinks.replace('__ID__','Top').replace('__ARROW__','↓').replace('__LINK__','BottomNavs').replace('__WHERE__','bottom')}
{parallelHtml}{NEWLINE if parallelHtml else ''}{navLinks.replace('__ID__','BottomNavs').replace('__ARROW__','↑').replace('__LINK__','Top').replace('__WHERE__','top')}
{makeBottom( BBBLevel, None, 'parallelVerse' )}'''
                parallelHtml = addReferenceNavigation(parallelHtml)
                assert checkHtml( f'Parallel {parRef}', parallelHtml )
                assert not filepath.is_file() # Check that we're not overwriting anything
                with open( filepath, 'wt', encoding='utf-8' ) as pHtmlFile:
                    pHtmlFile.write( parallelHtml )
                if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
                    vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(parallelHtml):,} characters written to {filepath}" )
                vLinksList.append( f'<a title="Go to parallel verse page" href="{filename}#Top">{'Intro' if c==-1 else f'{C}:{V}'}</a>' )
                if c == -1: # then we're doing the book intro
                    break # no need to loop -- we handle the entire intro in one go
            lastNumVerses = numVerses # for the previous chapter
    else:
        if BibleOrgSysGlobals.verbosityLevel >= 4: dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"createParallelVersePagesForBook {BBB} has {numChapters} chapters!!!" )
        assert BBB in ('INT','FRT',)
        # dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"createParallelVersePagesForBook {thisBible.books[BBB]=}" )

    # Indexes have no current chapter, so offer every chapter.
    chapterLinksParagraph = f'''<p class="chLst" id="chLst">{ourTidyBBBwithNotes} {' '.join( introLinks + [f'<a title="Go to parallel verse page" href="C{ps}V{chapterStartVerses[ps]}.htm#vsLst">Sg{ps}</a>' for ps in range(1,numChapters+1)] )}</p><!--chLst-->''' \
        if BBB=='PSA' else \
            f'''<p class="chLst" id="chLst">{ourTidyBbbWithNotes} {' '.join( introLinks + [f'<a title="Go to parallel verse page" href="C{chp}V1.htm#vsLst">C{chp}</a>' for chp in range(1,numChapters+1)] )}</p><!--chLst-->'''

    # Create index page for this book
    filename1 = 'index.htm'
    filepath1 = BBBFolder.joinpath( filename1 )
    top = makeTop(BBBLevel, None, 'parallelVerse', None, state, (BBB,),
            metadata=studyIndexMetadata('Parallel translations', BBB), canonicalPath=f'par/{BBB}/index.htm')
    # For Psalms, we don't list every single verse
    indexHtml = f'''{top}{adjBBBLinksHtml}{f'{NEWLINE}<h1 id="Top">{ourTidyBBBwithNotes} parallel songs index</h1>' if BBB=='PSA' else ''}{chapterLinksParagraph}{f'{NEWLINE}<h1 id="Top">{ourTidyBBBwithNotes} parallel verses index</h1>' if BBB!='PSA' else ''}{f'{NEWLINE}<p class="vsLst">{" ".join( vLinksList )}</p><!--vsLst-->' if BBB!='PSA' else ''}
{makeBottom( BBBLevel, None, 'parallelVerse' )}'''
    indexHtml = addReferenceNavigation(indexHtml)
    assert checkHtml( 'parallelIndex', indexHtml )
    with open( filepath1, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath1}" )

    # Write a second copy of the index page up a level
    # newBBBVLinks = []
    # for vLink in vLinksList:
    #     newBBBVLinks.append( vLink.replace('href="', f'href="{BBB}/') )
    # print( f"\n{vLinksList=}" )
    # print( f"\n{adjBBBLinksHtml=}" )
    # print( f"\n{chapterLinksParagraph=}" )
    filename2 = f'{BBB}.htm'
    filepath2 = folder.joinpath( filename2 )
    top = makeTop(level, None, 'parallelVerse', None, state, (BBB,),
            metadata=studyIndexMetadata('Parallel translations', BBB), canonicalPath=f'par/{BBB}/index.htm')
    # For Psalms, we don't list every single verse
    indexHtml = f'''{top}{adjBBBLinksHtml.replace('href="../', f'href="')}{f'{NEWLINE}<h1 id="Top">{ourTidyBBBwithNotes} parallel songs index</h1>' if BBB=='PSA' else ''}{chapterLinksParagraph.replace('href="', f'href="{BBB}/')}{f'{NEWLINE}<h1 id="Top">{ourTidyBBBwithNotes} parallel verses index</h1>' if BBB!='PSA' else ''}{f'''{NEWLINE}<p class="vsLst">{" ".join( vLinksList ).replace('href="', f'href="{BBB}/')}</p><!--vsLst-->''' if BBB!='PSA' else ''}
{makeBottom( level, None, 'parallelVerse' )}'''
    indexHtml = addReferenceNavigation(indexHtml)
    assert checkHtml( 'parallelIndex', indexHtml )
    with open( filepath2, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath2}" )

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 3:
        vPrint( 'Info', DEBUGGING_THIS_MODULE, f"  createParallelVersePagesForBook() finished processing {len(vLinksList):,} {BBB} verses." )
    return True
# end of createParallelVersePages.createParallelVersePagesForBook


def getPlainText( givenVerseEntryList ) -> str:
    """
    Takes a verseEntryList and converts it to a string of plain text words.

    Used to compare critical Greek versions.
    """
    return givenVerseEntryList.plain_text( 'v~' )
# end of createParallelVersePages.getPlainText


# def removeGreekPunctuation( greekText:str ) -> str:
#     """
#     Converts to lowercase and removes punctuation used in any Greek version.

#     Used to compare critical Greek versions.

#     Ported to Rust (openbibledata_rust.removeGreekPunctuation) for speed.
#     """
#     return _removeGreekPunctuationFromRust( greekText ) # The Rust port
# # end of createParallelVersePages.removeGreekPunctuation


GREEK_CASE_CLASS_DICT = { 'N':'Nom','n':'Nom', 'G':'Gen','g':'Gen', 'A':'Acc','a':'Acc', 'D':'Dat','d':'Dat', 'V':'Voc','v':'Voc', }
def brightenSRGNT( BBB:str, C:str, V:str, brightenTextHtml:str, verseEntryList, state:State ) -> tuple[str,list[str]]:
    """
    Take the SR-GNT text (which includes punctuation and might also include <br> characters)
        and match the words against our word table to link them
        and then colour the role participants

    Parameter brightenTextHtml might be something like this (Mrk 14:63):
        '<span class="SR-GNT_verseTextChunk">Ὁ δὲ ἀρχιερεὺς διαρρήξας τοὺς χιτῶνας αὐτοῦ λέγει, “Τί ἔτι χρείαν ἔχομεν μαρτύρων;</span>'
    """
    # dPrint( 'Normal', DEBUGGING_THIS_MODULE, f"brightenSRGNT( {BBB} {C}:{V} {brightenTextHtml}, {verseEntryList}, … )…" )
    brRef = f'{BBB}_{C}:{V}'

    wordFileName = 'OET-LV_NT_word_table.tsv'

    cleanedbrightenTextHtml = ( brightenTextHtml.replace( '¶', ' ' ).replace( '⇔', ' ' ).replace( '§', ' ' )
                            #  .replace( '’ ”', '’”' ).replace( '” ’', '”’' ).replace( NARROW_NON_BREAK_SPACE, ' ' ) # Leave NNBSP
                                .replace( NARROW_NON_BREAK_SPACE, ' ' ).replace( NON_BREAK_SPACE, ' ' )
                                .replace( EN_SPACE, ' ' ).replace( EM_SPACE, ' ' )
                                .replace( '<span class="SR-GNT_verseTextChunk">', '' ).replace( '</span>', '' )
                                .replace( '<br>', ' ' ).replace( '   ', ' ' ).replace( '  ', ' ' )
                                .rstrip()
                                )
    punctuatedGrkWords = [punctuatedGrkWord for punctuatedGrkWord in cleanedbrightenTextHtml.split() if punctuatedGrkWord not in ('’','’,','”','”,','’;')]
    strippedGrkWords = [punctuatedGrkWord.lstrip( '“‘˚(' ).rstrip( '.,?!:’ ”·;)–…' ) for punctuatedGrkWord in punctuatedGrkWords] # Includes (now) space between speech closing marks

    # Match Greek words to word numbers
    # word_table_indexes[wordTableName][BCV] -> (firstRowIndex, lastRowIndex): inclusive row numbers of this verse's rows in state.OETRefData['word_tables'] (built in Rust, see createSitePages)
    firstWordNumber,lastWordNumber = state.OETRefData['word_table_indexes'][wordFileName][brRef]
    currentWordNumber = firstWordNumber
    grkWordNumbers = []
    for strippedGrkWord in strippedGrkWords:
        assert strippedGrkWord, f"{brRef} {strippedGrkWords=} from {punctuatedGrkWords=} from {cleanedbrightenTextHtml=} from {brightenTextHtml=}"
        # print( f"  {brRef} {strippedGrkWord=} {currentWordNumber=} from ({firstWordNumber},{lastWordNumber})" )
        ref, greekWord, SRLemma, _GrkLemma, VLTGlossWordsStr, OETGlossWordsStr, glossCaps, probability, extendedStrongs, roleLetter, morphology, tagsStr = state.OETRefData['word_tables'][wordFileName][currentWordNumber].split( '\t' )
        # print( f"    A {currentWordNumber=} {ref=} {greekWord=}" )
        while probability!='X' and currentWordNumber < lastWordNumber:
            currentWordNumber += 1
            ref, greekWord, SRLemma, _GrkLemma, VLTGlossWordsStr, OETGlossWordsStr, glossCaps, probability, extendedStrongs, roleLetter, morphology, tagsStr = state.OETRefData['word_tables'][wordFileName][currentWordNumber].split( '\t' )
            # print( f"    B {currentWordNumber=} {ref=} {greekWord=}" )
        assert probability=='X', f"  {ref} {greekWord=} {currentWordNumber=} {probability=}"
        if not greekWord.startswith('κρ') and not greekWord.startswith('μακρ') and not greekWord.startswith('γενν'): # Seems there were some spelling changes
            # and greekWord not in ('κράββατον','κράββατόν'):
            if removeGreekAccents( greekWord.lower() ) != removeGreekAccents( strippedGrkWord.lower() ):
                logging.error( f"Unable to find word number for {brRef} {currentWordNumber=} {greekWord=} {strippedGrkWord=} {len(punctuatedGrkWords)=} {len(grkWordNumbers)=}" )
                break # We failed to match -- it's not critical so we'll just stop here (meaning we won't have all the word numbers for this verse)
            # assert greekWord.lower() == strippedGrkWord.lower(), f"{brRef} {currentWordNumber=} {greekWord=} {strippedGrkWord=} {len(punctuatedGrkWords)=} {grkWordNumbers=}"
        grkWordNumbers.append( currentWordNumber )
        assert currentWordNumber <= lastWordNumber
        currentWordNumber += 1
    if len(grkWordNumbers) != len(punctuatedGrkWords):
        logging.error( f"brighten SR-GNT was unable to find word numbers for all words for {brRef} (got {len(grkWordNumbers)} out of {len(punctuatedGrkWords)})" )

    # TODO: Not totally sure that we need these extras from https://github.com/Center-for-New-Testament-Restoration/SR files
    #           now that we have the word numbers for the Greek words
    allExtras = None
    for verseEntry in verseEntryList:
        # print( f"    vE {verseEntry=}" )
        marker, extras = verseEntry.getMarker(), verseEntry.getExtras()
        if extras: # Extras contain the info we need, like: ww @ 4 = 'Ἀρχὴ|lemma="ἀρχή" x-koine="αρχη" x-strong="G07460" x-morph="Gr,N,....NFS"'
            # print( f"      ME {marker=} {extras=}" )
            if allExtras is None:
                allExtras = list( extras )
            else: allExtras += list( extras )

    classKeySet = set()
    if allExtras:
        # Find each word in brightenTextHtml, find the word info in allExtras, and then update brightenTextHtml with more classes
        searchStartIndex = wordNumberIndex = extraIndexOffset = 0
        for _safetyCount1 in range( len(punctuatedGrkWords)+1 ):
            rawGrkWord = punctuatedGrkWords[wordNumberIndex]
            # print( f"brightenSRGNT {brRef} {rawGrkWord=} from {punctuatedGrkWords=} from {brightenTextHtml=}" )
            ixRawGrkWord = brightenTextHtml.index( rawGrkWord, searchStartIndex )
            # except ValueError:
            #     logging.critical( f"brightenSRGNT {brRef} couldn't find {rawGrkWord=} from {punctuatedGrkWords=} from {searchStartIndex=} {brightenTextHtml[searchStartIndex:searchStartIndex+3]=} in {brightenTextHtml=}" )
            #     assert False, "We want to stop here"
            #     continue
            # print( f"  aE {wordNumberIndex=} {rawGrkWord=} {searchStartIndex=} {ix=} {extraIndexOffset=}")
            # assert ix != -1
            simpleGrkWord = rawGrkWord.lstrip( '“‘˚(' )
            ixRawGrkWord += len(rawGrkWord) - len(simpleGrkWord) # Adjust for removal of any leading punctuation
            simpleGrkWord = simpleGrkWord.lstrip( ' ' ).rstrip( '.,?!:”’ ·;)–…' ) # Includes NNBSP
            assert simpleGrkWord.isalpha(), f"brightenSRGNT( {BBB} {C}:{V} failed with {simpleGrkWord=} from {punctuatedGrkWords=}"
            attribDict = {}
            for _safetyCount2 in range( 4 ):
                extraEntry = allExtras[wordNumberIndex+extraIndexOffset]
                # print( f"     {brightenTextHtml[ix:ix+20]=}… {extraEntry=}")
                extraType, extraText = extraEntry.getType(), extraEntry.getFullText()
                # print( f"       TyTxClTx {extraType=} {extraText=} {extraEntry.getCleanText()=}")
                if extraType != 'ww': extraIndexOffset += 1; continue # it could be a footnote or something
                if extraText.startswith( f'{simpleGrkWord}|' ):
                    extraText = extraText[len(simpleGrkWord)+1:] # Remove the word that we've just confirmed, left with something like 'lemma="ἁμαρτία" x-koine="αμαρτιασ" x-strong="G02660" x-morph="Gr,N,....AFP"'
                    for chunk in extraText.split( ' ' ):
                        fieldName, fieldValue = chunk.split( '=', 1 )
                        fieldValue = fieldValue.strip( '"' )
                        if fieldName.startswith( 'x-' ): fieldName = fieldName[2:]
                        if fieldName == 'morph':
                            assert fieldValue.startswith( 'Gr,' )
                            attribDict['role'] = fieldValue[3]
                            assert fieldValue[4] == ',', f"{BBB} {C}:{V} {fieldValue=} {extraType=} {extraEntry.getFullText()=}" # SR-GNT Mrk 1:1 has 'Gr,N,....NFS'
                            fieldValue = fieldValue[5:] # Get only the morph bit
                            assert len(fieldValue) == 7
                        elif fieldName == 'strong':
                            assert fieldValue[0] == 'G', f"{fieldValue=}"
                            fieldValue = fieldValue[1:] # Get only the numerical bit
                        # print( f"     {simpleGrkWord} {fieldName}='{fieldValue}'" )
                        attribDict[fieldName] = fieldValue
                    break
                print( f"Oops!!! {simpleGrkWord=} {extraText=}"); assert False, "We want to stop here"
            else: need_to_increase_count2_for_brightenSRGNT
            # print( f"    {attribDict=}" )
            try:
                wordLink = f'../../ref/GrkWrd/{getGreekWordpageFilename(grkWordNumbers[_safetyCount1], state )}#Top' # We'd prefer to link to our own word pages
            except IndexError:
                wordLink = f'''https://BibleHub.com/greek/{attribDict['strong'][:-1]}.htm''' # default to BibleHub by Strong's number if we don't know the word number
            if attribDict['role'] == 'V':
                caseClassName = 'grkVrb'
            elif attribDict['strong'] == '37560': # Greek 'οὐ' (ou) 'not'
                caseClassName = 'grkNeg'
            elif attribDict['morph'][4] != '.':
                try:
                    caseClassName = f'''grk{GREEK_CASE_CLASS_DICT[attribDict['morph'][4]]}'''
                except KeyError:
                    # print( f"{BBB} {C}:{V} {currentWordNumber=} {rawGrkWord=} {simpleGrkWord=} {attribDict=}" )
                    raise KeyError
            else: caseClassName = None
            if caseClassName: classKeySet.add( caseClassName )
            caseClassHtml = '' if not caseClassName else f'''class="{caseClassName}" ''' # Has a trailing space
            linkHtml = f'''<a title="{attribDict['role']}-{attribDict['morph']}" {caseClassHtml}href="{wordLink}">{simpleGrkWord}</a>'''
            beforeHtml = brightenTextHtml[:ixRawGrkWord]
            assert not beforeHtml.endswith( '.htm#Top">' ), f"brightenSRGNT about to wrongly embed an anchor after ...{beforeHtml[-80:]=}"
            brightenTextHtml = f'''{brightenTextHtml[:ixRawGrkWord-1]}<b>˚{linkHtml}</b>{brightenTextHtml[ixRawGrkWord+len(simpleGrkWord):]}''' \
                        if '˚' in rawGrkWord else \
                        f'''{beforeHtml}{linkHtml}{brightenTextHtml[ixRawGrkWord+len(simpleGrkWord):]}'''
            wordNumberIndex += 1
            if wordNumberIndex >= len(punctuatedGrkWords):
                break
            searchStartIndex = ixRawGrkWord + len(linkHtml)
        else: need_to_increase_count1_for_brightenSRGNT

    # Get the colour keys into the correct order
    classKeyList = []
    for classKey,classKeyHtml in GREEK_CASE_CLASS_KEY_DICT.items():
        if classKey in classKeySet:
            classKeyList.append( classKeyHtml )
    assert classKeyList

    return brightenTextHtml, classKeyList
# end of createParallelVersePages.brightenSRGNT


# HEBREW_CASE_CLASS_DICT = { 'N':'Nom','n':'Nom', 'G':'Gen','g':'Gen', 'A':'Acc','a':'Acc', 'D':'Dat','d':'Dat', 'V':'Voc','v':'Voc', }
def brightenUHB( BBB:str, C:str, V:str, brightenUHBTextHtml:str, verseEntryList, state:State ) -> tuple[str,list[str]]:
    """
    Take the UHB text (which includes punctuation and might also include <br> characters and footnote callers)
        and mark the role participants

    From https://git.door43.org/unfoldingWord/hbo_uhb:
        The UHB differs from the OSHB in a few respects (though more may be coming):

        Metadata—The UHB text includes various metadata to mark the text which create links to other content that our software uses.
            For example, we add links to our unfoldingWord® Translation Words articles where appropriate.
        Joined words (for example: inseparable prepositions, the definite article, conjunctive waw) are separated
                using a unicode WORD JOINER (U+2060) character instead of the / character that the OSHB uses.
        The UHB is encoded in USFM 3.0 instead of the OSIS that the OSHB uses.
        The UHB uses the versification scheme of the ULT instead of that of the OSHB (which is based on the WLC scheme common for Hebrew Bibles).
            The goal of this change is to simplify the translation and reference process for Gateway Language teams and supplemental resources
                (such as our translation helps suite).
            This may make some resources that are keyed to the WLC more difficult to use with the Hebrew text
                but it will likely simplify the use of many other resources that use an ASV/KJV style of versification.
        For each Ketiv/Qere occurrence, we have selected one of the forms for the main body of the text and have footnoted the other.
        In some instances, the UHB selects alternate readings (either in the text or in the footnotes) from the OSHB,
                usually on the basis of manuscripts other than the Leningrad Codex.
            These references include: Gen 13:10; Ruth 3:12, 3:15, 4:4; 2 Sam 2:9, 5:8, 22:8, 23:8; 1 Ki 12:12; 1 Chr 9:4;
                                        Isa 53:11; Jer 2:21, 6:6, 8:6, 8:10 [x2], 15:10, 18:16; Nah 2:1.

    Sadly it doesn't document the morphology field which contains a wide range of formats,
        e.g., "He,D", "He,Np", "He,Ncmsc", "He,Vqp3ms", and with colons: "He,R:R", "He,C:Ncmsa", "He,Ncmpc:Sp1cs"
        It seems that the colon is often correlated to a colon in strongs, e.g., "b:H1471a"
            but there are also word entries without a colon in strongs, yet one in the morphology!!!
    """
    UHBRef = f'{BBB}_{C}:{V}'
    if BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 5: fnPrint( DEBUGGING_THIS_MODULE, f"brightenUHB( {UHBRef} {brightenUHBTextHtml}, {verseEntryList}, … )" )

    wordFileName = 'OET-LV_OT_word_table.tsv'

    # NOTE: UHB wrongly has the ca fields before the \p field so they go onto the end of the previous lines
    # /w בָּ⁠הָֽר|lemma="הַר" strong="b:H2022" x-morph="He,Rd:Ncmsa"/w*׃
    # /ca 32/ca*
    # /p
    # /v 55
    # /va 32:1/va*
    # /w וַ⁠יַּשְׁכֵּ֨ם|lemma="שָׁכַם" strong="c:H7925" x-morph="He,C:Vhw3ms"/w*
    # gives
    # וַ⁠יִּזְבַּ֨ח יַעֲקֹ֥ב זֶ֨בַח֙ בָּ⁠הָ֔ר וַ⁠יִּקְרָ֥א לְ⁠אֶחָ֖י⁠ו לֶ⁠אֱכָל־לָ֑חֶם וַ⁠יֹּ֣אכְלוּ לֶ֔חֶם וַ⁠יָּלִ֖ינוּ בָּ⁠הָֽר׃ <span class="ca">32</span>
    # so we'll just ignore it

    adjustedBrightenUHBTextHtml, vaText, caText = brightenUHBTextHtml, None, None
    if '<span class="ca">' in adjustedBrightenUHBTextHtml: # First one is at Gen 31:54
        ixStartSpan = adjustedBrightenUHBTextHtml.index( '<span class="ca">' )
        ixEndSpan = adjustedBrightenUHBTextHtml.index( '</span>', ixStartSpan+17 )
        caText = adjustedBrightenUHBTextHtml[ixStartSpan+17:ixEndSpan]
        # print( f"{caText=}")
        assert ':' not in caText
        adjustedBrightenUHBTextHtml = f'{adjustedBrightenUHBTextHtml[:ixStartSpan]}{adjustedBrightenUHBTextHtml[ixEndSpan+7:]}' # Remove this non-Hebrew bit before we divide it into words
        # vC, vV = caText, '1'
    assert 'class="ca"' not in adjustedBrightenUHBTextHtml
    while '<span class="va">' in adjustedBrightenUHBTextHtml: # First one is at Gen 31:55
        ixStartSpan =  adjustedBrightenUHBTextHtml.index( '<span class="va">' )
        ixEndSpan = adjustedBrightenUHBTextHtml.index( '</span> ', ixStartSpan+17 )
        vaText = adjustedBrightenUHBTextHtml[ixStartSpan+17:ixEndSpan]
        adjustedBrightenUHBTextHtml = f'{adjustedBrightenUHBTextHtml[:ixStartSpan]}{adjustedBrightenUHBTextHtml[ixEndSpan+8:]}' # Remove this non-Hebrew bit before we divide it into words
    assert 'class="va"' not in adjustedBrightenUHBTextHtml
    while '<span class="d">' in adjustedBrightenUHBTextHtml: # First one is at Psalm 3
        # print( f"d in brightenUHB {adjustedBrightenUHBTextHtml=} from {UHBRef} {brightenUHBTextHtml=}" )
        # This one's different because the contents of the span are Hebrew words
        ixStartSpan =  adjustedBrightenUHBTextHtml.index( '<span class="d">' )
        ixEndSpan = adjustedBrightenUHBTextHtml.index( '</span>\n', ixStartSpan+16 )
        dText = adjustedBrightenUHBTextHtml[ixStartSpan+16:ixEndSpan]
        # print( f"{dText=} from {UHBRef} {brightenUHBTextHtml=}" ); assert False, "We want to stop here"
        adjustedBrightenUHBTextHtml = f'{adjustedBrightenUHBTextHtml[:ixStartSpan]}{dText}{adjustedBrightenUHBTextHtml[ixEndSpan+8:]}' # Remove only the non-Hebrew formatting bits before we divide it into words
        # print( f"  {UHBRef} {dText=} {adjustedBrightenUHBTextHtml=}" ); assert False, "We want to stop here"
        # vC, vV = dText.split(':') if ':' in vaText else (C, vaText)
    assert 'class="d"' not in adjustedBrightenUHBTextHtml
    while '<span class="fnCaller">' in adjustedBrightenUHBTextHtml: # First one is at Psalm 3
        # print( f"fnCaller in brightenUHB {adjustedBrightenUHBTextHtml=} from {UHBRef} {brightenUHBTextHtml=}" )
        # This one's different because the contents of the span are Hebrew words
        ixStartSpan =  adjustedBrightenUHBTextHtml.index( '<span class="fnCaller">' )
        ixEndSpan = adjustedBrightenUHBTextHtml.index( '</span>', ixStartSpan+23 )
        fnCallerText = adjustedBrightenUHBTextHtml[ixStartSpan+23:ixEndSpan]
        # print( f"{dText=} from {UHBRef} {brightenUHBTextHtml=}" ); assert False, "We want to stop here"
        adjustedBrightenUHBTextHtml = f'{adjustedBrightenUHBTextHtml[:ixStartSpan]}{adjustedBrightenUHBTextHtml[ixEndSpan+7:]}' # # Remove this non-Hebrew bit before we divide it into words
        # print( f"  {UHBRef} {fnCallerText=} {adjustedBrightenUHBTextHtml=}" )
        # vC, vV = dText.split(':') if ':' in vaText else (C, vaText)
    assert 'class="fnCaller"' not in adjustedBrightenUHBTextHtml
    # The following line is no longer true, because we now include footnotes on these pages
    # assert 'span' not in adjustedBrightenUHBTextHtml, f"{UHBRef} {adjustedBrightenUHBTextHtml=} from {brightenUHBTextHtml=}"
    assert checkHtml( f'adjustedBrightenUHBTextHtml {UHBRef}', adjustedBrightenUHBTextHtml, segmentOnly=True ) # TODO: REMOVE This should be irrelevant/unnecessary
    cleanedAdjustedBrightenUHBTextHtml = ( adjustedBrightenUHBTextHtml.replace( '\n<br>', ' ').replace( '<br>', ' ')
                          .replace( NARROW_NON_BREAK_SPACE, ' ' ) # Used after variant verse numbers (\\va fields)
                          .replace( '<span class="UHB_verseTextChunk">', '' ).replace( '</span>', '' )
                          .replace( '¶', ' ')
                          .replace( '־', ' ־ ') # We surrounded maqaf by spaces so it's processed like a word
                          .replace( '׀', ' ׀ ' ) # Same for HEBREW PUNCTUATION PASEQ U+05C0
                          .replace( '  ', ' ').replace( '   ', ' ')
                        #   .replace( '\n<hr style="width:40%;margin-left:0;margin-top: 0.3em">\n', '' )
                          )
    try:
        cleanedAdjustedBrightenUHBTextHtml, _footnoteStuff = cleanedAdjustedBrightenUHBTextHtml.split( '<hr class="line-before-footnotes">\n' )
        # print( f"{_footnoteStuff}" )
    except ValueError: # No footnotes
        assert 'class="fn"' not in cleanedAdjustedBrightenUHBTextHtml
    assert 'width:40%' not in cleanedAdjustedBrightenUHBTextHtml, f"{UHBRef} {cleanedAdjustedBrightenUHBTextHtml=}"
    punctuatedHebWords = cleanedAdjustedBrightenUHBTextHtml.split( ' ' )
    strippedHebWords = []
    for punctuatedHebWord in punctuatedHebWords:
        if punctuatedHebWord in ('פ', 'ס'):
            continue # Standalone paragraph markers, including at the end of a verse
        if punctuatedHebWord.endswith( '׃׆ס' ):
            punctuatedHebWord = punctuatedHebWord[:-3] # Remove 'sof pasuq' and 'reverse nun' and 'samekh' Hebrew characters
        if punctuatedHebWord.endswith( '׃פ' ) or punctuatedHebWord.endswith( '׃ס' ): # We don't want to remove these from the end of normal words
            punctuatedHebWord = punctuatedHebWord[:-2] # Remove 'sof pasuq' and 'pe' or 'samekh' Hebrew characters
        strippedHebWords.append( punctuatedHebWord.lstrip( '“‘˚(' ).rstrip( '.,?!:”’·;)–…׃') ) # Last rstrip one is 'sof pasuq' and 'pe' & 'samekh' Hebrew characters
    # print( f"  brightenUHB strippedHebWords={str(strippedHebWords).replace(WJ,'')}" )

    try:
        hebWordNumbers = matchedHebrewWordRows(BBB, C, V, strippedHebWords, state)
    except (VersificationMappingError, KeyError, ValueError) as error:
        logging.warning('Hebrew word alignment unavailable for %s: %s', UHBRef, error)
        return brightenUHBTextHtml, []

    allExtras = None
    for verseEntry in verseEntryList:
        # print( f"    vE {verseEntry=}" )
        marker, extras = verseEntry.getMarker(), verseEntry.getExtras()
        if extras: # Extras contain the info we need, like: ww @ 4 = 'Ἀρχὴ|lemma="ἀρχή" x-koine="αρχη" x-strong="G07460" x-morph="Gr,N,....NFS"'
            # print( f"      ME {marker=} {extras=}" )
            if allExtras is None:
                allExtras = list( extras )
            else: allExtras += list( extras )

    assert checkHtml( f'Middle of brightenedUHB {UHBRef}', brightenUHBTextHtml, segmentOnly=True )
    classKeySet = set()
    if allExtras:
        # Find each word in brightenTextHtml, find the word info in allExtras, and then update brightenTextHtml with more classes
        searchStartIndex = verseWordNumberIndex = extraIndexOffset = 0
        for _safetyCount1 in range( len(strippedHebWords)+1 ):
            assert checkHtml( f'Extras loop top for brightenedUHB {UHBRef} {_safetyCount1=}', brightenUHBTextHtml, segmentOnly=True )
            rawHebWord = strippedHebWords[verseWordNumberIndex]
            if BibleOrgSysGlobals.verbosityLevel >= 4: dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"Start of {UHBRef} loop1 {_safetyCount1=} {verseWordNumberIndex=} {rawHebWord=}" )
            # assert 'span' not in rawHebWord # No longer true now that we have footnotes included for display
            if rawHebWord.startswith( '\n' ):
                assert UHBRef in ('NUM_26:1','SA1_20:42'), f"brightenUHB {UHBRef} {rawHebWord=} from {brightenUHBTextHtml=}"
                rawHebWord = rawHebWord[1:]
            assert '\n' not in rawHebWord, f"brightenUHB {UHBRef} {rawHebWord=} from {brightenUHBTextHtml=}"
            attribDict = {}
            if rawHebWord in '־׀': # maqaf and paseq
                attribDict['lang'] = 'He'
                attribDict['morph'] = ['maqaf' if rawHebWord=='־' else 'paseq']
                verseWordNumberIndex += 1
                if verseWordNumberIndex >= len(strippedHebWords):
                    break
                # searchStartIndex = ixRawHebWord + len(simpleHebWord)
                searchStartIndex += 1
                extraIndexOffset -= 1 # Stops the extras from advancing
                continue # nothing more to do in this loop
            if BibleOrgSysGlobals.verbosityLevel >= 4: dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  About to search for {rawHebWord=} in {searchStartIndex=} {brightenUHBTextHtml[searchStartIndex:]=} {brightenUHBTextHtml[searchStartIndex:].count(rawHebWord)=}")
            try: ixRawHebWord = brightenUHBTextHtml.index( rawHebWord, searchStartIndex )
            except ValueError as e:
                logging.critical( f"brightenUHB {UHBRef} couldn't find {rawHebWord=} {searchStartIndex=} in {brightenUHBTextHtml}, {verseEntryList}: {e}" )
                assert False, "We want to stop here"
                verseWordNumberIndex += 1
                if verseWordNumberIndex >= len(strippedHebWords):
                    break
                continue # TODO: Why did this happen?
            if BibleOrgSysGlobals.verbosityLevel >= 4: dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  aE {verseWordNumberIndex=} ({len(rawHebWord)}) {rawHebWord=} {searchStartIndex=} {ixRawHebWord=} {extraIndexOffset=}")
            assert ixRawHebWord != -1
            simpleHebWord = rawHebWord.lstrip( '“‘˚(' ) # TODO: Why do we need to do this again? Seems redundant
            # print( f"({len(simpleHebWord)}) {simpleHebWord=}" )
            ixRawHebWord += len(rawHebWord) - len(simpleHebWord) # Adjust for removal of any leading punctuation
            simpleHebWord = simpleHebWord.rstrip( '.,?!:”’·;)–…׃' ) # Last ones are 'sof pasuq' and was 'pe' & samekh Hebrew characters
            # if '\u2060' not in simpleHebWord: # word joiner '⁠' -- this fails for words like 'בְּ\u2060רֵאשִׁ֖ית' which has a word-joiner in it
            #     assert simpleHebWord.isalpha(), f"{simpleHebWord=}" # This doesn't seem to work for Hebrew, e.g., word 'בָּרָ֣א' fails
            #       so do this instead
            assert ',' not in simpleHebWord and ':' not in simpleHebWord and '.' not in simpleHebWord and '¦' not in simpleHebWord, f"brightenUHB {UHBRef} {simpleHebWord=} from {adjustedBrightenUHBTextHtml=} from {brightenUHBTextHtml=}"
            if '־' in simpleHebWord: assert False, "We want to stop here" # maqaf
            for _safetyCount2 in range( 4 ): # we use this instead of while True to use extraIndexOffset to step past any possible footnotes, etc.
                # print( f"     Loop2 {_safetyCount2} {verseWordNumberIndex=} {extraIndexOffset=} sum={verseWordNumberIndex+extraIndexOffset} {len(allExtras)=}")
                try: extraEntry = allExtras[verseWordNumberIndex+extraIndexOffset]
                except IndexError: break # not sure why wordNumberIndex is too high (even with extraIndexOffset=0) and this happens -- first one at Gen 3:15
                # print( f"     {brightenUHBTextHtml[ixRawHebWord:ixRawHebWord+20]=}… {extraEntry=}")
                extraType, extraText = extraEntry.getType(), extraEntry.getFullText()
                # print( f"       TyTxClTx {extraType=} {extraText=} {extraEntry.getCleanText()=}")
                if extraType != 'ww': extraIndexOffset += 1; continue # it could be a footnote or something
                if extraText.startswith( f'{simpleHebWord}|' ):
                    extraText = extraText[len(simpleHebWord)+1:] # Remove the word that we've just confirmed, left with something like 'lemma="ἁμαρτία" x-koine="αμαρτιασ" x-strong="G02660" x-morph="Gr,N,....AFP"'
                    for extraTextChunk in ( extraText
                                        #    .replace( 'תּוּבַל קַיִן', 'תּוּבַל_קַיִן' ) # Need special handling for Tubal-Cain (Gen 4:22 onwards) with a space in the lemma
                                        #    .replace( 'בְּאֵר שֶׁבַע', 'בְּאֵ_שֶׁבַע' ) # Need special handling for Be'er Sheba (Gen 21:14 onwards) with a space in the lemma
                                        #    .replace( 'קִרְיַת אַרְבַּע', 'קִרְיַת_אַרְבַּע' ) # Need special handling for Kiriath Arba (Gen 23:2 onwards) with a space in the lemma
                                        #    .replace( 'בְּאֵר לַחַי רֹאִי', 'בְּאֵר_לַחַי_רֹאִי' ) # Need special handling for Be’er-Lahai-Roi (Gen 24:62 onwards) with a space in the lemma
                                        #    .replace( 'בֵּית לֶחֶם', 'בֵּית_לֶחֶם' ) # Need special handling for Beth Lechem / Bethlehem (Gen 35:19 onwards) with a space in the lemma
                                        #    .replace( 'בַּעַל חָנָן', 'בַּעַל_חָנָן' ) # Need special handling for Ba'al Hanan (Gen 36:38 onwards) with a space in the lemma
                                            .rstrip().split( '" ' ) ): # Use the double quote so we don't need every special case with a space in the UHB 'lemma' field
                        # print( f"    UHB {BBB} {C}:{V} {extraTextChunk=} from {extraText=}")
                        fieldName, fieldValue = extraTextChunk.split( '=', 1 )
                        fieldValue = fieldValue.strip( '"' )
                        if fieldName.startswith( 'x-' ): fieldName = fieldName[2:]
                        if fieldName == 'strong':
                            # assert 'H' in fieldValue, f"{fieldValue=}" # Can be something like 'b:H7225' or "l"
                            assert fieldValue.count( 'H' ) <= 1, f"{fieldValue=}" # Can be something like 'b:H7225' or "l"
                            # Seems that the ':' is a morpheme separator
                            strongs = []
                            for subFieldValue in fieldValue.split( ':' ):
                                # print( f"      strong {subFieldValue=}" )
                                if subFieldValue[0] == 'H':
                                    subFieldValue = subFieldValue[1:]
                                    # assert subFieldValue.isdigit() # Fails on '7760a'
                                assert 1 <= len(subFieldValue) <= 5
                                strongs.append( subFieldValue )
                            fieldValue = strongs
                        elif fieldName == 'morph':
                            # print( f"      morph field {fieldValue=}")
                            if ':' in attribDict['strong']: # 'strong' in attribDict and
                                assert fieldValue.count(':') == attribDict['strong'].count( ':' )
                            assert fieldValue.startswith( 'He,' ) or fieldValue.startswith( 'Ar,' ), f"{fieldValue=}"
                            attribDict['lang'] = fieldValue[:2]
                            fieldValue = fieldValue[3:] # Remove unneeded? language prefix
                            # Seems that the ':' is a morpheme separator in the UHB
                            morphs = []
                            for subFieldValue in fieldValue.split( ':' ):
                                # print( f"        morph {subFieldValue=}" )
                                assert 1 <= len(subFieldValue) <= 6
                                morphs.append( subFieldValue )
                            fieldValue = morphs
                        # print( f"     {simpleHebWord} {fieldName}='{fieldValue}'" )
                        attribDict[fieldName] = fieldValue
                    break
                # print( f"Oops!!! No match for {simpleHebWord=} {extraText=}")
                # TODO: Why do we have to disable the next two lines for NEH 7:68
            #     assert False, "We want to stop here"
            # else: need_to_increase_count2_for_brightenUHB
            # print( f"    {attribDict=}" )
            try:
                wordLink = f'../../ref/HebWrd/{getHebrewWordpageFilename(hebWordNumbers[_safetyCount1], state )}#Top' # We'd prefer to link to our own word pages
            except IndexError:
                wordLink = f'''https://BibleHub.com/greek/{attribDict['strong'][:-1]}.htm''' # default to BibleHub by Strong's number if we don't know the word number
            # NOTE: We have almost identical code in liven_berean_text in the Rust openbibledata_rust module (was livenOETWordLinks in OETHandlers.py)
            caseClassName = None
            try:
                for subMorph in attribDict['morph']:
                    if subMorph[0] == 'V':
                        caseClassName = 'hebVrb'
                        break
            except KeyError:
                logging.error( f"Error: {UHBRef} no morph available for {simpleHebWord=} from {rawHebWord=} from {strippedHebWords=}" )
            try:
                for subStrong in attribDict['strong']:
                    # print( f"{subStrong=}" )
                    try: subStrongInt = getSmallLeadingInt( subStrong ) # Ignores suffixes like a,b,c
                    except ValueError: continue
                    if subStrongInt in (369, 3808): # Hebrew 'אַיִן' 'ayin' 'no', or 'לֹא' (lo) 'not'
                        caseClassName = 'hebNeg'
                        break
                    if subStrongInt in (430,410,433): # Hebrew 'אֱלֹהִים' 'ʼelohīm', 'אֵל' 'El'
                        caseClassName = 'hebEl'
                        break
                    if subStrongInt in (3068,3050): # Hebrew 'יְהוָה' 'Yahweh', 'יָהּ' 'Yah'
                        caseClassName = 'hebYhwh'
                        break
            except KeyError:
                logging.error( f"Error: {UHBRef} no strongs available for {simpleHebWord=} from {rawHebWord=} from {strippedHebWords=}" )
            # elif attribDict['morph'][4] != '.':
            #     try:
            #         caseClassName = f'''heb{HEBREW_CASE_CLASS_DICT[attribDict['morph'][4]]}'''
            #     except KeyError:
            #         print( f"{UHBRef} {currentWordNumber=} {rawHebWord=} {simpleHebWord=} {attribDict=}" )
            #         raise KeyError
            if caseClassName: classKeySet.add( caseClassName )
            caseClassHtml = '' if not caseClassName else f'''class="{caseClassName}" ''' # Has a trailing space
            adjusted_morphology_fields = []
            if 'morph' in attribDict:
                for some_morph in attribDict['morph']:
                    if len(some_morph) <= 2: # We expand these short ones
                        if some_morph[0]=='A': adjusted_morphology_fields.append( OSHB_ADJECTIVE_DICT[some_morph] ); continue
                        if some_morph[0]=='C': adjusted_morphology_fields.append( 'conjunction' ); continue
                        if some_morph[0]=='D': adjusted_morphology_fields.append( 'adverb' ); continue
                        if some_morph[0]=='N': adjusted_morphology_fields.append( OSHB_NOUN_DICT[some_morph] ); continue
                        if some_morph[0]=='P': adjusted_morphology_fields.append( OSHB_PRONOUN_DICT[some_morph] ); continue
                        if some_morph[0]=='R': adjusted_morphology_fields.append( OSHB_PREPOSITION_DICT[some_morph] ); continue
                        if some_morph[0]=='S': adjusted_morphology_fields.append( OSHB_SUFFIX_DICT[some_morph] ); continue
                        if some_morph[0]=='T': adjusted_morphology_fields.append( OSHB_PARTICLE_DICT[some_morph] ); continue
                        raise ValueError( "Some unexpected short Hebrew morphology '{some_morph}'")
                    adjusted_morphology_fields.append( some_morph )
            titleHtml = f'''title="{'Aramic ' if attribDict['lang']=='Ar' else ''}{', '.join(adjusted_morphology_fields)}" ''' if 'morph' in attribDict else ''
            # print( f"            {titleHtml=} {caseClassHtml=} {wordLink=} {simpleHebWord=}" )
            linkHtml = f'<a {titleHtml}{caseClassHtml}href="{wordLink}">{simpleHebWord}</a>'
            # print( f"            {linkHtml=}" )
            beforeHtml = brightenUHBTextHtml[:ixRawHebWord]
            # print( f"              {beforeHtml=}" )
            # afterHtml = brightenUHBTextHtml[ixRawHebWord+len(simpleHebWord):]
            # print( f"              {afterHtml=}" )
            assert not beforeHtml.endswith( '.htm#Top">' ), f"brightenUHB about to wrongly embed an anchor after ...{beforeHtml[-80:]=}"
            # print( f"              after='{brightenUHBTextHtml[ixRawHebWord+len(simpleHebWord):]}'" )
            brightenUHBTextHtml = f'{beforeHtml}{linkHtml}{brightenUHBTextHtml[ixRawHebWord+len(simpleHebWord):]}'
            assert checkHtml( f'Extras loop bottomA for brightenedUHB {UHBRef} {_safetyCount1=}', brightenUHBTextHtml, segmentOnly=True )
            verseWordNumberIndex += 1
            if verseWordNumberIndex >= len(strippedHebWords):
                break
            searchStartIndex = ixRawHebWord + len(linkHtml)
            searchHtml = brightenUHBTextHtml[searchStartIndex:]
            # print( f"              {searchHtml=}" )
            assert checkHtml( f'Extras loop bottomB for brightenedUHB {UHBRef} {_safetyCount1=}', brightenUHBTextHtml, segmentOnly=True )
        else: need_to_increase_safetyCount1_for_brightenUHB

    # Get the colour keys into the correct order
    classKeyList = []
    for classKey,classKeyHtml in HEBREW_CASE_CLASS_KEY_DICT.items():
        if classKey in classKeySet:
            classKeyList.append( classKeyHtml )
    # assert classKeyList # TODO: re-enable once the above is working better

    assert checkHtml( f'Finished brightenedUHB {UHBRef}', brightenUHBTextHtml, segmentOnly=True )
    return brightenUHBTextHtml, classKeyList
# end of createParallelVersePages.brightenUHB


def rememberPossibleUnmatchedProperNames( parRef:str, thisVerseEntryList, state:State ) -> None:
    """
    Was 1,650
    """
    if BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 5: fnPrint( DEBUGGING_THIS_MODULE, f"rememberPossibleUnmatchedProperNames( {parRef} {thisVerseEntryList}, … )" )

    for verseEntry in thisVerseEntryList:
        marker, verseText = verseEntry.getMarker(), verseEntry.getCleanText()
        # if not verseText: print( f"rememberPossibleUnmatchedProperNames {marker=} {verseText=}")
        if verseEntry.getMarker() == 'v~':
            for word in verseText.split():
                assert '(diy)' not in word, f"   {parRef} {marker=} {word=} from {verseText=}"
                word = word.split('¦')[0] # Get rid of word number
                if word[0] in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' \
                and '/(' not in word \
                and word not in (
                    'A','An', 'And','Again', 'All', 'Allow', 'Also', 'Am', 'About', 'Accept', 'Acquit', 'Actually', 'Add', 'Adorn', 'Adulteries', 'Adultresses', 'Afflict', 'After', 'Against', 'Alas', 'Alleging', 'Already',
                        'Although', 'Altogether', 'Always', 'Among', 'Ancestors', 'Answered', 'Antiquity', 'Apart', 'Appoint', 'Approach', 'Arise', 'Arms', 'Arrogant', 'Arrows', 'Asia', 'Asian', 'Assemble', 'Assuredly', 'Attack',
                        'Abandon','Abhor', 'Abhoring','Abundance', 'Acquire', 'Aha', 'Ascribe', 'Ask', 'At', 'Anger', 'Angry', 'Anguish', 'Another', 'Answer', 'Anxiety', 'Any', 'Anyone', 'Apples', 'Apply', 'Are','Avenge', 'Avoid', 'Awake',
                    'But','If','Because','As','Be','Though','Thus','Then','May','Or','According',
                    'In','To','Of','Under',
                    'The','That','Both','Every','Having',
                    'I','He','You','My', 'Many',
                    'Why','How','Which', 'Not','Oh',
                    'Back', 'Bad', 'Balances', 'Bare', 'Before', 'Bind', 'Blessings', 'Boast', 'By','Bear', 'Beautiful', 'Became', 'Become', 'Bed[s]', 'Blameless',
                        'Break', 'Bring',
                    'Call', 'Calloused', 'Came', 'Camels', 'Carefully', 'Case', 'Cast', 'Cattle', 'Cause', 'Cease', 'Cedars', 'Certain', 'Certainly', 'Change', 'Charcoal', 'Cheeks', 'Cherish', 'Cherubims', 'Chief', 'Chiefs', 'Child',
                        'Children', 'Chislon', 'Circumcise', 'Circumcision', 'Cities', 'City', 'Claim', 'Clean', 'Cleanse', 'Close', 'Clothe', 'Clothed', 'Clothing', 'Cloud', 'Clouds', 'Coming', 'Command', 'Commander', 'Complete',
                        'Completely', 'Completeness', 'Concerning', 'Condemns', 'Confronted', 'Correct','Contentions', 'Coverings',
                    'Daughter', 'Daughters',
                        'Dead','Death', 'Deceit', 'Deceitfulness', 'Deliver', 'Desolations',
                        'Did', 'Disaster', 'Discipline', 'Discretion', 'Divination',
                        'Does',
                        'Draw', 'Drink', 'Drive', 'Drunkenness',
                    'Eat','End', 'Endure', 'Establish', 'Everything', 'Execute', 'Expressly', 'Eyes', 'Each', 'Earlier', 'Earnestly', 'Ears', 'Eaten', 'Eggs', 'Either', 'Emperor', 'Encompassed', 'Encourage',
                        'Enemies', 'Enlarge', 'Enroll', 'Enrolled', 'Enrollment', 'Entered', 'Ephod', 'Even', 'Ever', 'Everyone', 'Evil', 'Evil-', 'Exalt', 'Exceedingly', 'Except', 'Expel', 'Explain', 'Extol', 'Eye',
                    'Come','Do','Judge','Increase','Make','Open','Remember','Truly','Yes',
                    'Fear', 'Feet', 'Fine', 'Fir', 'Five', 'Foolishness', 'Fools', 'For', 'For/Because', 'Four', 'Friend', 'From',
                        'Face', 'Faces', 'Faithful', 'Fall', 'Falsehood', 'Far', 'Favor', 'Fell', 'Fellow-imitators', 'Fifty', 'Fill', 'Filled', 'Finally', 'Fire', 'First', 'Flash', 'Flee', 'Flies', 'Flocks', 'Food', 'Foolish',
                         'Foot', 'Forbid', 'Forget', 'Forgets', 'Forgive', 'Formless', 'Forty', 'Found', 'Foxes', 'Freedmen', 'Fruit', 'Fulfill', 'Furthermore', 'Futility',
                    'Gather', 'Girded', 'Give', 'Go','Good', 'Goodness',
                        'Grace', 'Gracious', 'Grain', 'Grass', 'Great', 'Greater', 'Greatly', 'Greet', 'Greetings', 'Groaning', 'Grow',
                        'Guard', 'Guards', 'Guilt', 'Gave', 'Generation', 'Generously', 'Glorious', 'Glory', 'Going',
                    'Hand', 'Hands', 'Harm', 'Has', 'Hatred', 'Haughtiness', 'Healing', 'Her/its', 'Here', 'His/its', 'House', 'Honey', 'Honour', 'Honoured', 'Hope',
                        'Ha', 'Had', 'Half', 'Half-hearted', 'Happy', 'Harbours', 'Harness', 'Hasten', 'Hate', 'Have', 'Hear', 'Heard', 'Heart', 'Hebrew', 'Help', 'Hide', 'Hiding', 'Hill', 'Him', 'Himself',
                        'His', 'Hollow', 'Honor', 'Honored', 'Horses', 'Houses', 'However', 'Humankind', 'Hungry', 'Hunt', 'Hurry', 'Husbands', 'Hush', 'Hypocrite', 'Hypocrites',
                    'If/because', 'In/on/at/with', 'Incline', 'Iniquities', 'Insight', 'Iron', 'Is', 'It',
                        'Idols', 'Imitators', 'Immediately', 'In/on', 'Indeed', 'Inheritance', 'Inoffensive', 'Instead',
                        'Instruct', 'Instruction', 'Integrity', 'Interpret', 'Into', 'Iota', 'Israelite',
                    'Joy', 'Just',
                    'Keep',
                    'Lastly', 'Laziness', 'Leave', 'Length', 'Lest', 'Let', 'Light', 'Like', 'Likewise', 'Linen', 'Lips', 'Listen', 'Little', 'Loyalty', 'LORD', 'Land', 'Last', 'Law', 'Lay', 'Lead', 'Leaders',
                        'Learn', 'Led', 'Left', 'Legs', 'Leviathan', 'Levites', 'Libyans', 'Life', 'Lift', 'Lifts', 'Likeness', 'Limit', 'Line', 'Livestock', 'Living', 'Loaves', 'Look',
                    'Made', 'Maim', 'Majestic','Male', 'Man', 'Market', 'Master', 'Masters', 'Maxims', 'Memory', 'Men', 'Mercies', 'Merciful', 'Mercy', 'Mesopotamia', 'Might',
                        'Mighty', 'Milk', 'Mind', 'Miserable',
                        'Money', 'Moons', 'More', 'Mortal', 'Most', 'Mount', 'Mountain', 'Mountains', 'Mouth', 'Move', 'Much', 'Multitude', 'Mute', 'Mystery',
                    'Naked', 'Nard', 'Nation', 'Nations', 'Near', 'Need', 'Neither', 'Networks', 'Never', 'Nevertheless', 'New', 'Night', 'No', 'Nobles', 'Noises', 'None', 'Nor', 'Nothing', 'Now',
                    'Oak', 'Oaks', 'Observe', 'Offering', 'Officials', 'Offscouring', 'Oh/the', 'Oil', 'Old', 'Olive',
                        'On', 'On/upon/above', 'On/upon/above/on', 'Only', 'Other', 'Others', 'Otherwise', 'Out', 'Outside', 'Over', 'Overpower', 'Overseeing', 'Overtake',
                    'Pay', 'Payment', 'People', 'Persuades', 'Perverse', 'Plans', 'Playing', 'Poverty', 'Praise', 'Priests', 'Prophesy', 'Punish', 'Purim', 'Pursues', 'Put',
                        'Pardon', 'Parents', 'Part', 'Pass', 'Path', 'Pay',
                        'Peace', 'Peoples', 'Perhaps', 'Perversity', 'Physician', 'Pillars', 'Plan', 'Planted', 'Plead', 'Please', 'Pleased',
                        'Pleiades', 'Poison', 'Polish', 'Portion', 'Posts', 'Pour', 'Power',
                        'Pray', 'Prepare', 'Present', 'Preserve', 'Princes', 'Proclaim', 'Profit', 'Profusely', 'Prophesies', 'Prophets', 'Prostitution', 'Prove', 'Provide', 'Provisions',
                    'Q', 'Queen', 'Quickly', 'Quiver',
                    'Rage', 'Raise','Recesses', 'Recount', 'Remove', 'Restrain', 'Rightly', 'Rock', 'Roll', 'Ravished', 'Really', 'Rebellious', 'Receive', 'Recline',
                        'Red', 'Redeem', 'Redeemer', 'Redemption', 'Refrain', 'Rejoice', 'Release', 'Religion', 'Remain', 'Remembrance', 'Repay', 'Repent', 'Report',
                        'Requite', 'Rescue', 'Restore', 'Return', 'Revealed', 'Revive', 'Rewarded', 'Rich', 'Ride', 'Right', 'Rise', 'River', 'Rivers',
                        'Roar','Roaring',
                    'Say','Satan','Sacrifices', 'Salt', 'Scale[s]', 'Seek', 'Send', 'Seven', 'She',
                        'See', 'Self',
                        'Silver', 'Since', 'Sing', 'Sinners', 'Sit', 'Sitting',
                        'Skin',
                        'Slave', 'Slaves',
                        'Small',
                        'Sober', 'Sojourn', 'Someone', 'Songs', 'Sons', 'Soul', 'Sound', 'South', 'Sovereign', 'Sow',
                        'Speaking',
                        'Square',
                        'Stand', 'Standing', 'Stay', 'Steadfast', 'Steal', 'Steps', 'Stiff-necked', 'Stones', 'Stood', 'Straight', 'Straw', 'Streams', 'Strength', 'Strike', 'Strings',
                        'Such', 'Suddenly', 'Suffer', 'Sufficient', 'Summon', 'Sun', 'Surrender', 'Surrounded', 'Survive', 'Sustain',
                        'Sweep', 'Sword', 'Swore',
                        'Six', 'So', 'Some', 'Speak', 'Splendour', 'Still', 'Stone', 'Stretch', 'Struck', 'Sudden', 'Supplications', 'Surely', 'Swallow', 'Swamps',
                        'Sackcloth', 'Sacrifice', 'Said', 'Sanctify', 'Sat', 'Satisfied', 'Satisfy', 'Save', 'Saw', 'Says', 'Scatter', 'Scorn', 'Sea', 'Seal', 'Search',
                        'Seed', 'Seeing', 'Seen', 'Sell', 'Separate', 'Serpents', 'Servant', 'Servants', 'Serve', 'Set', 'Sevens', 'Severely',
                        'Shake', 'Sharp', 'Shepherd', 'Shepherds', 'Shoots', 'Shoulder', 'Shoulder-pieces', 'Shout', 'Show',
                    'THE', 'Take', 'Taken', 'Teacher', 'Tell', 'Ten', 'Testing', 'There', 'Thereafter', 'Therefore', 'These', 'They', 'This',
                        'Thorns', 'Three', 'Throw', 'Two',
                        'To/for', 'To/from', 'Toil(s)', 'Traders', 'Train', 'Treasure', 'Tremble', 'Trembling', 'Truth', 'Turbans', 'Twelve',
                        'Taverns', 'Teach', 'Teaches', 'Teeth', 'Temptation', 'Tent', 'Tents', 'Terrified', 'Terrify', 'Terror','Testimonies',
                         'Than', 'Thankfulness', 'Third', 'Threshed', 'Threshing', 'Through', 'Throughout', 'Tie', 'Tightly', 'Time', 'Times',
                         'Today', 'Together', 'Tomorrow', 'Took', 'Touch', 'Tramples', 'Treat', 'Tribulation', 'Trust', 'Trustworthy', 'Turn',
                    'Understand', 'Until', 'Utterly',
                    'Vineyards',
                    'Water', 'Waters', 'We', 'Wealth', 'What', 'Whatever', 'When', 'Where', 'Wherever', 'Whether', 'Who', 'Whoever', 'Whom', 'Whomever',
                        'Will', 'Wise', 'With', 'Wounds', 'Wail', 'Wait', 'Wake', 'Walk', 'Warrior', 'Wash', 'Watch', 'Webs', 'Weigh', 'Well', 'Were', 'Whence', 'Whenever', 'While', 'White', 'Whole',
                        'Wickedness', 'Widows', 'Wife', 'Wildly', 'Willing', 'Wine', 'Winnow', 'Within', 'Wives', 'Woe', 'Wolf', 'Woman', 'Women', 'Wonders', 'Wormwood', 'Worthy', 'Would', 'Write', 'Writhe',
                    'Yet', 'You(pl)','Your(pl)',
                    'Behold','YHWH','DOM',
                    # Names that only have short vowels and no unusual consonants
                    'Bilgah',
                    'Dammeseq',
                    'Edom',
                    'Gezer',
                    'Hinnom',
                    'Melek','Meshek','Mosheh',
                    'Nogah','Nefeg',
                    'Shemesh','shemesh', 'Shoham',
                    'Zered',
                    ):
                    foundAny = False
                    for checkChar in 'āēīōūₐₑₒəʸḩⱪţʦˊ':
                        if checkChar in word:
                            foundAny = True
                            break
                    if not foundAny:
                        state.possibleUnmatchedProperNames.add( word )
# end of createParallelVersePages.brightenUHB



def briefDemo() -> None:
    """
    Main program to handle command line parameters and then run what they want.
    """
    BibleOrgSysGlobals.introduceProgram( __name__, PROGRAM_NAME_VERSION, LAST_MODIFIED_DATE )

    # Demo the html object
    pass
# end of createParallelVersePages.briefDemo

def fullDemo() -> None:
    """
    Full demo to check class is working
    """
    BibleOrgSysGlobals.introduceProgram( __name__, PROGRAM_NAME_VERSION, LAST_MODIFIED_DATE )

    # Demo the html object
    pass
# end of createParallelVersePages.fullDemo

if __name__ == '__main__':
    from multiprocessing import set_start_method, freeze_support
    set_start_method('fork') # The default was changed on POSIX systems from 'fork' to 'forkserver' in Python3.14
    freeze_support() # Multiprocessing support for frozen Windows executables

    # Configure basic Bible Organisational System (BOS) set-up
    parser = BibleOrgSysGlobals.setup( SHORT_PROGRAM_NAME, PROGRAM_VERSION, LAST_MODIFIED_DATE )
    BibleOrgSysGlobals.addStandardOptionsAndProcess( parser )

    fullDemo()

    BibleOrgSysGlobals.closedown( PROGRAM_NAME, PROGRAM_VERSION )
# end of createParallelVersePages.py
