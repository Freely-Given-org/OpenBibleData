#!/usr/bin/env -S uv run
# -\*- coding: utf-8 -\*-
# SPDX-FileCopyrightText: © 2023 Robert Hunt <Freely.Given.org+OBD@gmail.com>
# SPDX-License-Identifier: CC0-1.0
#
# createSitePages.py
#
# Module handling OpenBibleData createSitePages functions
#
# Copyright (C) 2023-2026 Robert Hunt
# Author: Robert Hunt <Freely.Given.org+OBD@gmail.com>
# This source code is marked with CC0 1.0 Universal.
#    To view a copy of this license, visit http://creativecommons.org

"""
Main module creating the HTML site.

Creates the OpenBibleData site with
    Whole document (‘book’) pages
    Section pages
    Whole chapter pages
    Parallel verse pages
    Parallel passage pages
    Hebrew and Greek word and lemma pages
and more pages to come hopefully.

CHANGELOG:
    2023-05-04 Added 'About OBD' page
    2023-05-31 Added BLB
    2023-06-01 Added TSN
    2023-07-19 Converted versions dictkeys to list for nicer display
    2023-07-30 Added selected verses from some other versions
    2023-08-16 Added PHM and put MRK between JHN and MAT
    2023-08-30 Added PHP for RV
    2023-08-31 Added COL for RV
    2023-09-06 Added list of selected versions on details pages (in TEST mode only)
    2023-09-25 Added search page
    2023-10-01 Added ROM for RV
    2023-10-10 Added German Luther 1545 Bible
    2023-10-20 Added CO2 for RV
    2023-10-24 Creates a BCV index into the OET-LV word table
    2023-12-29 Started adding OET OT
    2024-01-02 Make sure all HTML folders contain an index file
    2024-01-11 Load all OET-LV NT books
    2024-03-21 Handle two word tables for OET
    2024-04-04 Create 'OET Key' page
    2024-04-21 Create 'OBD News' page
    2024-11-01 Add Topics pages
    2025-01-31 Autofocus on search box on search page
    2025-02-19 Add OETBible as keyword on some pages
    2025-02-20 Add missing verses links to OET details pages
    2025-02-21 Use function from html.py for making view list bar
    2025-03-03 Allow settings to choose when parallel verse pages are built (early, late, or never)
    2025-03-24 Make TEST verse-only version links point to that particular version on parallel pages
    2025-09-07 Add Kingdom pages
    2025-10-29 Move kingdom pages into ref/
    2025-11-04 Fix multiprocessing prelude for Python3.14
    2025-11-16 Don't include un-asked-for OET-RV books (was including all loaded books like for other versions, i.e., all books)
    2026-01-07 Added OET Logo
    2026-04-01 Added JSON word files in app/
    2026-04-22 Section indexes are now made BEFORE pickling
    2026-07-04 Added OBI pictures and a few more version numbers on About page, etc.
    2026-08-22 Added FRT to OET books (even though no OET-LV version)
    2026-08-24 Implemented multiprocessing for creating the per-version book, chapter, and section pages
    2026-08-25 The OETHandlers functions are now imported from the Rust openbibledata_rust module (the Python OETHandlers.py was deleted).
    2026-08-28 Preload all CSS stylesheets in the parent before creating forked workers so
                    they share one copy-on-write cache instead of each re-loading them.
    2026-09-01 Fixed some bad links on the details page(s)
    2026-09-04 Added a separate program version number string in State
    2026-09-16 Replace assert quirk on program completion with a better summary
    2026-10-16 Report worker failures promptly via BOS, including abnormal process exits.
    2026-10-23 Use the configured destination in the search-index command.
    2026-10-24 Build version navigation in OET or traditional order with matching book labels.
    2026-10-29 Load and validate the independent OET-LV DC word table.
    2026-10-30 Create UHG and UGG details pages and list them immediately after UTN in AllDetails.
    2026-10-30 Prepare lexical associations before dependent dictionary and reference pages.
    2026-10-30 Prepare topic and tagged-entity associations for study views.
    2026-10-31 Copy the shared occurrence-list filtering script with site assets.
    2026-10-31 Include progressive reference-index filtering with the site assets.
    2026-11-01 Always generate dictionary licence details independently of loaded study notes.
    2026-11-01 Copy the common Bible navigation script with the site assets.
    2026-11-01 Prepare every version's section destinations before any parallel pages.
    2026-11-01 Generate and publish native search data with the site.
    2026-11-02 Validate staged search before deployment and keep its intermediate records private.
    2026-11-05 Describe site resources and navigation pages in their search metadata.
    2026-11-06 Preserve independent OET Downloads during cleanup and publication.
    2026-11-09 Introduce the OET reader with its full name, draft status and available reading links.
    2026-11-09 Identify the OET reader directory as the preferred landing-page URL.
    2026-11-11 Explain the OET-RV updated-measure formatting in the OET key.
    2026-11-16 Copy Tyndale Open Bible Dictionary maps from state.BibleLocations['TOBD'].
    2026-11-19 Make the UBS HOTTP details page (and clean its folder).
    2026-11-22 Drop the parentheses around traditional names in OET book-link hover titles.
    2026-11-25 Copy the OET wide logo and logo mark (linked from generated pages) from createPages/logos/.
    2026-12-07 Include OET-RV FRT and INT (if loaded) in its books to process, so they're built and in its book navigation bar.
    2026-12-08 Add the reading Plans pages (pln/).
    2026-12-08 Only recommend the bySection mode on version index pages for versions with section headings.
"""
from pathlib import Path
import os
import shutil
from downloadPublication import cleanVersionFolder, moveGeneratedEntry
import glob
from datetime import date
import logging
from parallel import runParallelPages
from collections import defaultdict

import BibleOrgSys.BibleOrgSysGlobals as BibleOrgSysGlobals
from BibleOrgSys.BibleOrgSysGlobals import fnPrint, vPrint, dPrint, BOOKLIST_OT39, BOOKLIST_NT27
import bos_books_codes_py

from settings import State, state, reorderBooksForOETVersions
from navigation import bookNavigationOrder, bookAbbreviation, bookName
from pageMetadata import metadataBookName
from Bibles import preloadVersions
from openbibledata_rust import getOETTidyBBB, getOETBookName, build_word_table_snapshot_py, build_word_table_index
from createBookPages import createOETBookPages, createBookPages
from createChapterPages import createOETSideBySideChapterPages, createChapterPages
from createSectionPages import createOETSectionLists, createOETSectionPages, createSectionLists, createSectionPages
from createParallelPassagePages import createParallelPassagePages
from createParallelVersePages import createParallelVersePages
from createVerseListPages import createVerseListPages
from createTopicPages import createTopicPages, createKingdomPages
from createPlanPages import createPlanPages
from createOETInterlinearPages import createOETInterlinearPages
from createOETReferencePages import createOETReferencePages
from createAppJsonFiles import createAppJsonFiles
from Dict import createTyndaleDictPages, createUBSDictionaryPages
from html import makeTop, makeViewNavListParagraph, makeBottom, checkHtml, preloadCSSStyles
from spellCheckEnglish import printSpellCheckSummary


LAST_MODIFIED_DATE = '2026-12-08' # by RJH
SHORT_PROGRAM_NAME = "createSitePages"
PROGRAM_NAME = "OpenBibleData (OBD) Create Site Pages"
PROGRAM_VERSION = '1.5.0'
PROGRAM_NAME_VERSION = f'{SHORT_PROGRAM_NAME} v{PROGRAM_VERSION}'

DEBUGGING_THIS_MODULE = False # Adds debugging output

NEWLINE = '\n'


def _createSitePages() -> bool:
    """
    Build all the pages in a temporary location
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, "_createSitePages()")
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"_createSitePages() running in {'TEST' if state.TEST_MODE_FLAG else 'production'} mode with {'all production books' if state.ALL_PRODUCTION_BOOKS_FLAG else 'reduced books being loaded'} for {f'{len(state.TEST_VERSIONS_ONLY)}/' if state.TEST_VERSIONS_ONLY else ''}{len(state.BibleLocations):,} Bible versions…" )
    if state.TEST_MODE_FLAG:
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
            vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"    {state.TEST_BOOK_LIST=}" )

    try: os.makedirs( state.TEMP_BUILD_FOLDER )
    except FileExistsError:
        assert os.path.isdir( state.TEMP_BUILD_FOLDER )
        _cleanHTMLFolders( state.TEMP_BUILD_FOLDER, state )

    # Preload our various Bibles
    for versionAbbreviation in state.BibleVersions:
        state.booksToLoad[versionAbbreviation] = BOOKLIST_OT39 if state.booksToLoad[versionAbbreviation]==['OT'] \
                                            else BOOKLIST_NT27 if state.booksToLoad[versionAbbreviation]==['NT'] \
                                            else state.booksToLoad[versionAbbreviation] # NOTE: We don't replace ['ALL'] because that is 'all available', including 'FRT','XXA', etc.
    numLoadedVersions = preloadVersions( state )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"\nPreloaded {len(state.preloadedBibles)} Bible versions: {list(state.preloadedBibles.keys())}" )
    # preloadUwTranslationNotes( state )
    # fillSelectedVerses( state )

    # Load our OET worddata tables
    state.OETRefData = {} # This is where we will store all our temporary ref data
    state.OETRefData['word_tables'] = {}
    lvBible = state.preloadedBibles['OET-LV']
    assert 2 <= len(lvBible.ESFMWordTables) <= 3, f"{len(lvBible.ESFMWordTables)=}"
    # print( f"{lvBible.ESFMWordTables=}" )
    for wordTableFilename in lvBible.ESFMWordTables:
        assert wordTableFilename.endswith( '.tsv' )
        if lvBible.ESFMWordTables[wordTableFilename] is None:
            lvBible.loadESFMWordFile( wordTableFilename )
        # print( f"{type(lvBible.ESFMWordTables[wordTableFilename])}" )
        state.OETRefData['word_tables'][wordTableFilename] = lvBible.ESFMWordTables[wordTableFilename]
        columnHeaders = state.OETRefData['word_tables'][wordTableFilename][0]
        # print( f"{columnHeaders=}")
        if '_OT_' in wordTableFilename:
            assert columnHeaders == 'Ref\tRowType\tMorphemeRowList\tLemmaRowList\tStrongs\tMorphology\tWord\tNoCantillations\tMorphemeGlosses\tContextualMorphemeGlosses\tWordGloss\tContextualWordGloss\tGlossCapitalisation\tGlossPunctuation\tGlossOrder\tGlossInsert\tRole\tNesting\tTags' # If not, probably need to fix some stuff
        elif '_NT_' in wordTableFilename:
            assert columnHeaders == 'Ref\tGreekWord\tSRLemma\tGreekLemma\tVLTGlossWords\tOETGlossWords\tGlossCaps\tProbability\tStrongsExt\tRole\tMorphology\tTags' # If not, probably need to fix some stuff
        elif '_DC_' in wordTableFilename:
            from oetDeuterocanon import DC_COLUMN_HEADERS
            assert columnHeaders == DC_COLUMN_HEADERS, f'{wordTableFilename}: {columnHeaders!r}'

    # Make a BCV index to the OET word tables
    #   Each OET-LV word table is a list of raw TSV row strings (row 0 is the header).
    #   For every row there's a 'Ref' field like 'MAT_1:1w3'; the BCV key is the part
    #   before the first 'w' (e.g. 'MAT_1:1').
    #   word_table_indexes[table]['MAT_1:1'] == (firstRowIndexInTable, lastRowIndexInTable)
    #   of the run of consecutive rows covering that verse (inclusive, using the table's
    #   natural index including the header row at index 0).
    #   This index is consumed at points of use in createOETInterlinearPages and
    #   createParallelVersePages to find the word rows for a given verse.
    #   Built in Rust (bcv_index.rs → openbibledata_rust.build_word_table_index) —
    #   byte-identical to the old Python loop it replaces.
    state.OETRefData['word_table_indexes'] = {}
    for wordTableFilename in lvBible.ESFMWordTables:
        state.OETRefData['word_table_indexes'][wordTableFilename] = build_word_table_index( state.OETRefData['word_tables'][wordTableFilename] )

    from lexicalLinks import prepareLexicalAssociations
    prepareLexicalAssociations(state)
    from studyReferences import prepareStudyAssociations
    prepareStudyAssociations(state)

    # Determine our inclusive list of books for all versions
    allBBBs = set()
    for BBB in bos_books_codes_py.get_all_bos_book_codes():
        for versionAbbreviation in state.BibleVersions:
            if versionAbbreviation == 'OET': continue # OET is a pseudo version (OET-RV plus OET-LV)
            if versionAbbreviation in state.versionsWithoutTheirOwnPages: continue # We don't worry about these few selected verses here
            if state.TEST_VERSIONS_ONLY and versionAbbreviation not in state.TEST_VERSIONS_ONLY: continue # Didn't load these ones
            if versionAbbreviation == 'TTN': continue
            for bookEntry in state.booksToLoad[versionAbbreviation]:
                if bookEntry == BBB or bookEntry == 'ALL':
                    if BBB in state.preloadedBibles[versionAbbreviation]:
                        allBBBs.add( BBB )
    # Now put them in the proper print order
    state.allBBBs = bos_books_codes_py.get_sequence_list( list(allBBBs) )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"\nDiscovered {len(state.allBBBs)} books across {len(state.preloadedBibles)} versions: {state.allBBBs}" )

    # Determine our list of books to process for each version
    state.BBBsToProcess, state.BBBLinks = {}, {}
    for versionAbbreviation in state.BibleVersions:
        # if versionAbbreviation == 'OET': continue # This isn't a real version
        if versionAbbreviation == 'OET': # This isn't a real version
            lvBible = state.preloadedBibles['OET-LV']
            rvBible = state.preloadedBibles['OET-RV']
            rvBooks = rvBible.books.keys() if 'ALL' in state.booksToLoad[rvBible.abbreviation] else state.booksToLoad[rvBible.abbreviation]
            lvBooks = lvBible.books.keys() if 'ALL' in state.booksToLoad[lvBible.abbreviation] else state.booksToLoad[lvBible.abbreviation]
            # state.BBBsToProcess['OET'] = reorderBooksForOETVersions( [rvKey for rvKey in rvBooks if rvKey in lvBooks or rvKey=='FRT'] )
            state.BBBsToProcess['OET'] = reorderBooksForOETVersions( rvBooks )
            state.BBBLinks['OET'] = []
            for BBB in state.BBBsToProcess['OET']:
                filename = f'{BBB}.htm'
                ourTidyBBB = getOETTidyBBB( BBB, addNotes=True )
                state.BBBLinks['OET'].append( f'''<a title="{bookName(BBB,'OET')}" href="{filename}#Top">{ourTidyBBB}</a>''' )
        else: # not OET
            if state.TEST_VERSIONS_ONLY and versionAbbreviation not in state.TEST_VERSIONS_ONLY: continue # Didn't load these ones
            thisBible = state.preloadedBibles[versionAbbreviation]
            thisBibleBooksToLoad = state.booksToLoad[versionAbbreviation]
            # print( f'{versionAbbreviation}: {thisBible=} {thisBibleBooksToLoad=}' )
            # if versionAbbreviation in state.selectedVersesOnlyVersions:
            #     state.BBBsToProcess[versionAbbreviation] = []
            #     assert isinstance( thisBible, dict )
            #     for BBB,_C,_V in thisBible: # a dict with keys like ('REV', '1', '3')
            #         if BBB not in state.BBBsToProcess[versionAbbreviation]:
            #             state.BBBsToProcess[versionAbbreviation].append( BBB )
            # else: # not selectedVersesOnlyVersions
            if versionAbbreviation not in state.selectedVersesOnlyVersions:
                if versionAbbreviation == 'OET-RV':
                    # OET_RV_BOOK_LIST only includes the front matter in test mode, but we want it whenever it was loaded
                    state.BBBsToProcess[versionAbbreviation] = [BBB for BBB in ('FRT','INT')
                                                                    if BBB in thisBible.books and BBB not in state.OET_RV_BOOK_LIST] \
                                                                + state.OET_RV_BOOK_LIST
                else: state.BBBsToProcess[versionAbbreviation] = list( thisBible.books.keys() )
                state.BBBsToProcess[versionAbbreviation] = bookNavigationOrder(
                    state.BBBsToProcess[versionAbbreviation], versionAbbreviation )
                state.BBBLinks[versionAbbreviation] = []
                ourBBBsToProcess = BOOKLIST_NT27 if state.BBBsToProcess[versionAbbreviation]==['NT'] \
                            else BOOKLIST_OT39 if state.BBBsToProcess[versionAbbreviation]==['OT'] \
                            else state.BBBsToProcess[versionAbbreviation]
                for BBB in ourBBBsToProcess:
                    # We include FRT here if there is one, but it will be excluded later where irrelevant
                    if BBB=='FRT' \
                    or 'ALL' in thisBibleBooksToLoad \
                    or BBB in thisBibleBooksToLoad:
                        filename = f'{BBB}.htm'
                        ourTidyBBB = bookAbbreviation( BBB, versionAbbreviation, addNotes=True )
                        state.BBBLinks[versionAbbreviation].append( f'''<a title="{bookName(BBB, versionAbbreviation)}" href="{filename}#Top">{ourTidyBBB}</a>''' )

    # Ok, let's go create some static pages
    assert 'discoveryResults' in state.preloadedBibles['OET-RV'].__dict__
    assert 'discoveryResults' in state.preloadedBibles['OET-LV'].__dict__
    createOETSectionLists( state.preloadedBibles['OET-RV'], state ) # Have to do this early for section references

    # Fix up any missing haveSectionHeadings discovery flags and prebuild each version's section lists
    #   sequentially BEFORE we start creating pages using forked processes
    #   (forked children inherit our state, but any changes they make to their copy are lost when they exit)
    for versionAbbreviation, thisBible in state.preloadedBibles.items():
        if versionAbbreviation not in ('TTN',) \
        and versionAbbreviation in state.versionsWithoutTheirOwnPages: continue # We don't worry about these few selected verses here
        assert 'discoveryResults' in thisBible.__dict__
        if 'haveSectionHeadings' not in thisBible.discoveryResults['ALL']: # probably we have no books that actually loaded
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 2:
                dPrint( 'Normal', DEBUGGING_THIS_MODULE, f"Adding discoveryResults 'haveSectionHeadings' for {thisBible.abbreviation}: no books loaded?" )
            thisBible.discoveryResults['ALL']['haveSectionHeadings'] = False # We need this in several places
        if versionAbbreviation not in ('TOSN','TTN','SOTN','UTN') \
        and thisBible.discoveryResults['ALL']['haveSectionHeadings']:
            createSectionLists( 2, thisBible, state ) # Prebuild the section lists (see note above)

    # Do individual verse pages first because they give more detailed error messages for source Bible formatting errors
    # TODO: We could use multiprocessing to do all these at once
    #   (except that state is quite huge with all preloaded versions and hence expensive to pickle)
    if state.CREATE_PARALLEL_VERSE_PAGES == 'FIRST':
        createParallelVersePages( 1, state.TEMP_BUILD_FOLDER.joinpath('par/'), state )
    elif not state.CREATE_PARALLEL_VERSE_PAGES:
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"NOT GENERATING {'TEST ' if state.TEST_MODE_FLAG else ''}parallel verse pages." )
    elif state.CREATE_PARALLEL_VERSE_PAGES != 'LAST': have_invalid_value

    if state.CREATE_BOOK_AND_OTHER_PAGES_FLAG:
        state.chaptersWithImages = defaultdict( list )
        # Parse every stylesheet on the parent side now, BEFORE any forked
        #   multiprocessing children are created, so they all inherit the same
        #   already-cached CSS instead of each re-reading the files independently.
        preloadCSSStyles()
        build_word_table_snapshot_py( state ) # Build the COW word-table snapshot in the PARENT BEFORE forking any multiprocessing children, so every forked worker inherits the identical pre-split row cache instead of each re-splitting the word tables independently.
        if 'OET' in state.BibleVersions: # this is a special case
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
                vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"Creating {'TEST ' if state.TEST_MODE_FLAG else ''}version pages for OET…" )
            versionFolder = state.TEMP_BUILD_FOLDER.joinpath( f'OET/' )
            _createOETVersionPages( 1, versionFolder, state.preloadedBibles['OET-RV'], state.preloadedBibles['OET-LV'], state )
            _createOETMissingVersesPage( 1, versionFolder )

        mpParameters = [] # (versionAbbreviation,) tuples for the forked workers
        for versionAbbreviation, thisBible in state.preloadedBibles.items(): # doesn't include OET pseudo-translation
            if versionAbbreviation in state.versionsWithoutTheirOwnPages:
                if versionAbbreviation == 'TTN': continue # These ones don't even have a folder
                # We just write a very bland index page here
                versionName = state.BibleNames[versionAbbreviation]
                indexHtml = f'<h1 id="Top">{versionName}</h1>'
                top = makeTop(1, None, 'site', None, state, metadata=(
                    versionName,
                    f'Find the source and copyright details for {versionName} on Open Bible Data.'))
                folder = state.TEMP_BUILD_FOLDER.joinpath( f'{versionAbbreviation}/' )
                os.makedirs( folder )
                filepath = folder.joinpath( 'index.htm' )
                assert not filepath.is_file() # Check that we're not overwriting anything
                with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
                    indexHtmlFile.write( f'''{top}{indexHtml}\n<p class="note"><a href="details.htm">See copyright details.</p><!--note-->\n{makeBottom( 1, None, 'site' )}''' )
                if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
                    vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"    {len(indexHtml):,} characters written to {filepath}" )
            else: # these versions should have the full pages
                if versionAbbreviation == 'TTN': continue # Not actually a Bible version
                if not state.TEST_MODE_FLAG or versionAbbreviation not in ('OEB','WEBBE','WMBB','NET','LSV','FBV','TCNT','T4T','LEB',
                                                        'BBE','Moff','JPS','ASV','DRA','YLT','Drby','RV','Wbstr',
                                                        'KJB-1769','Bshps','Gnva','Cvdl','TNT','Wycl'):
                    # In test mode, we don't usually need to make all those pages, even just for the test books
                    if BibleOrgSysGlobals.maxProcesses > 1 \
                    and not BibleOrgSysGlobals.alreadyMultiprocessing: # Use multiprocessing for these full version pages
                        mpParameters.append( (versionAbbreviation,) )
                    else: # no multiprocessing available -- do this version sequentially
                        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
                            vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"Creating {'TEST ' if state.TEST_MODE_FLAG else ''}version pages for {thisBible.abbreviation} ({thisBible.name})…" )
                        versionFolder = state.TEMP_BUILD_FOLDER.joinpath( f'{thisBible.abbreviation}/' )
                        _createVersionPages( 1, versionFolder, thisBible, state )
        if mpParameters:
            # NOTE: We use an explicit 'fork' context because Python 3.14 changed the default start method
            #        to 'forkserver' which would NOT inherit our huge module-level state (12 GiB of Bibles).
            #        Forked children share that memory copy-on-write, so this costs almost nothing extra.
            # NOTE: Outputs (including error and warning messages) from the various versions may be interspersed.
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
                vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"\nCreating {'TEST ' if state.TEST_MODE_FLAG else ''}version pages for {len(mpParameters):,} versions using {BibleOrgSysGlobals.maxProcesses:,} forked processes…" )
            results = runParallelPages(_createVersionPages_MP, mpParameters,
                taskNames=[f'version {p[0]}' for p in mpParameters])
            assert len(results) == len(mpParameters)
            assert all(results)

        if 'OET' in state.BibleVersions: # this is a special case
            rvBible, lvBible = state.preloadedBibles['OET-RV'], state.preloadedBibles['OET-LV']
            if rvBible.discoveryResults['ALL']['haveSectionHeadings'] or lvBible.discoveryResults['ALL']['haveSectionHeadings']:
                versionFolder = state.TEMP_BUILD_FOLDER.joinpath( f'OET/' )
                createOETSectionPages( 2, versionFolder.joinpath('bySec/'), rvBible, lvBible, state )
        state.sectionsWithImages = defaultdict( list )
        mpSectionParameters = [] # (versionAbbreviation,) tuples for the forked workers
        for versionAbbreviation, thisBible in state.preloadedBibles.items(): # doesn't include OET pseudo-translation
            if versionAbbreviation not in ('TTN',) \
            and versionAbbreviation in state.versionsWithoutTheirOwnPages: continue # We don't worry about these few selected verses here
            if versionAbbreviation not in ('TOSN','TTN','SOTN','UTN') \
            and thisBible.discoveryResults['ALL']['haveSectionHeadings']: # We don't make separate notes pages
                if BibleOrgSysGlobals.maxProcesses > 1 \
                and not BibleOrgSysGlobals.alreadyMultiprocessing: # Use multiprocessing for these section pages
                    mpSectionParameters.append( (versionAbbreviation,) )
                else: # no multiprocessing available -- do this version sequentially
                    versionFolder = state.TEMP_BUILD_FOLDER.joinpath( f'{thisBible.abbreviation}/' )
                    createSectionPages( 2, versionFolder.joinpath('bySec/'), thisBible, state )
        if mpSectionParameters:
            # NOTE: The section lists were prebuilt sequentially by the earlier pass above,
            #        so the forked children only need to read them while writing each version's own bySec/ folder.
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
                vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"\nCreating {'TEST ' if state.TEST_MODE_FLAG else ''}section pages for {len(mpSectionParameters):,} versions using {BibleOrgSysGlobals.maxProcesses:,} forked processes…" )
            results = runParallelPages(_createSectionPages_MP, mpSectionParameters,
                taskNames=[f'version {p[0]}' for p in mpSectionParameters])
            assert len(results) == len(mpSectionParameters)
            assert all(results)

    if state.CREATE_PARALLEL_VERSE_PAGES == 'LAST':
        createParallelVersePages( 1, state.TEMP_BUILD_FOLDER.joinpath('par/'), state )
    elif not state.CREATE_PARALLEL_VERSE_PAGES:
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"NOT GENERATING {'TEST ' if state.TEST_MODE_FLAG else ''}parallel verse pages." )
    elif state.CREATE_PARALLEL_VERSE_PAGES != 'FIRST': have_invalid_value

    if not state.REUSE_EXISTING_WORD_PAGES_FLAG:
        createVerseListPages( 1, state.TEMP_BUILD_FOLDER.joinpath('lst/'), state )
        createOETInterlinearPages( 1, state.TEMP_BUILD_FOLDER.joinpath('ilr/'), state )
        createParallelPassagePages( 1, state.TEMP_BUILD_FOLDER.joinpath('rel/'), state )
        createTopicPages( 1, state.TEMP_BUILD_FOLDER.joinpath('tpc/'), state )
        createKingdomPages( 2, state.TEMP_BUILD_FOLDER.joinpath('ref/Kingdoms/'), state )
        createUBSDictionaryPages( 1, state.TEMP_BUILD_FOLDER.joinpath('UBS/'), state )
        createTyndaleDictPages( 1, state.TEMP_BUILD_FOLDER.joinpath('dct/'), state )
        createOETReferencePages( 1, state.TEMP_BUILD_FOLDER.joinpath('ref/'), state )
        createAppJsonFiles( 1, state.TEMP_BUILD_FOLDER.joinpath('app/'), state )
    else:
        # Don't rebuild these reference pages -- we'll reuse the existing folders full of pages
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"\nNOT GENERATING new {'TEST ' if state.TEST_MODE_FLAG else ''}reference pages (Interlinear & parallel passages, topic and kingdom pages, OET html & json word pages, UBS dict, Tyndale Dict)." )

    createPlanPages( 1, state.TEMP_BUILD_FOLDER.joinpath('pln/'), state ) # Quick, so always rebuilt
    _createDetailsPages( 0, state.TEMP_BUILD_FOLDER, state )
    if state.CREATE_SEARCH_INDEX_FLAG:
        from searchIndex import buildSearch
        searchSummary = buildSearch(state.TEMP_BUILD_FOLDER, state)
        vPrint('Normal', DEBUGGING_THIS_MODULE,
               f"Native search: {searchSummary['passages']:,} passages in {searchSummary['versions']} resources, {searchSummary['seconds']:.1f}s.")
    _createSearchPage( 0, state.TEMP_BUILD_FOLDER, state )
    if state.CREATE_SEARCH_INDEX_FLAG:
        from searchIndex import validateSearch
        validateSearch(state.TEMP_BUILD_FOLDER)
    _createAboutPage( 0, state.TEMP_BUILD_FOLDER, state )
    _createNewsPage( 0, state.TEMP_BUILD_FOLDER, state )
    _createOETKeyPage( 0, state.TEMP_BUILD_FOLDER, state )

    _createMainIndexPage( 0, state.TEMP_BUILD_FOLDER, state )

    state.preloadedBibles = None # Reduce memory use now

    if state.CREATE_PARALLEL_VERSE_PAGES and state.DO_SPELL_CHECKS_FLAG:
        printSpellCheckSummary( state ) # Collected while making parallel verse pages

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"\n{state.TEMP_BUILD_FOLDER} is {_getFolderSize(state.TEMP_BUILD_FOLDER)//1_000_000:,} MB" )

    if state.UPDATE_ACTUAL_SITE_WHEN_BUILT_FLAG and not state.TEST_VERSIONS_ONLY and state.CREATE_PARALLEL_VERSE_PAGES:
        # Clean away any existing folders so we can copy in the newly built stuff
        try: os.makedirs( f'{state.DESTINATION_FOLDER}/' )
        except FileExistsError: # they were already there
            assert os.path.isdir( state.DESTINATION_FOLDER )
            _cleanHTMLFolders( state.DESTINATION_FOLDER, state )

        try: # Now move the site from our temporary build location to overwrite the destination location
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
                vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"Moving files and folders from {state.TEMP_BUILD_FOLDER}/ to {state.DESTINATION_FOLDER}/…" )
            count = 0
            for fileOrFolderPath in state.TEMP_BUILD_FOLDER.glob('*'):
                if fileOrFolderPath.name == '.searchRecords':
                    continue # Intermediate source exports are not website assets.
                if state.CREATE_SEARCH_INDEX_FLAG and fileOrFolderPath.name in ('search', 'Search.htm', 'Search.css', 'search.js', 'searchCore.js', 'searchWorker.js'):
                    continue # Publish search after all of its passage destinations.
                if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 3:
                    vPrint( 'Info', DEBUGGING_THIS_MODULE, f"    Moving {fileOrFolderPath} to {state.DESTINATION_FOLDER}/…" )
                # Note: shutil.copy2 is the same as copy but keeps metadata like creation and modification times
                moveGeneratedEntry(fileOrFolderPath, state.DESTINATION_FOLDER)
                count += 1
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
                vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  Moved {count:,} folders and files into {state.DESTINATION_FOLDER}/." )
        except Exception as e:
            logging.critical( f"Oops, something went wrong copying folders/files into {state.DESTINATION_FOLDER}/: {e} with {fileOrFolderPath=}" )
            raise # Never publish a new search manifest against an incomplete site.

        try: # We also need to copy the TOBD maps across
            TOBDmapSourceFolder = os.path.join( state.BibleLocations['TOBD'], 'Maps/artfiles/' )
            TOBDmapDestinationFolder = state.DESTINATION_FOLDER.joinpath( 'dct/' )
            try: os.makedirs( TOBDmapDestinationFolder )
            except FileExistsError: pass # it was already there
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
                vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"Copying TOBD maps from {TOBDmapSourceFolder} to {TOBDmapDestinationFolder}/…" )
            count = 0
            for imgFilepath in glob.glob( f'{TOBDmapSourceFolder}/*.png' ):
                if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 3:
                    vPrint( 'Info', DEBUGGING_THIS_MODULE, f"    Copying {imgFilepath} to {TOBDmapDestinationFolder}/…" )
                # Note: shutil.copy2 is the same as copy but keeps metadata like creation and modification times
                try:
                    shutil.copy2( imgFilepath, f'{TOBDmapDestinationFolder}/' )
                    count += 1
                except FileNotFoundError as e:
                    logging.critical( f"TOBD image file problem: {e}" )
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
                vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  Copied {count:,} maps into {TOBDmapDestinationFolder}/." )
        except Exception as e:
            logging.critical( f"Oops, something went wrong copying image files into {state.DESTINATION_FOLDER}/: {e} with {imgFilepath=}" )

        try: # We need to copy the .css and .js files across
            count = 0
            for filepath in glob.glob( '*.css' ):
                if filepath == 'Search.css':
                    continue # Search keeps styles and scripts with its immutable generation.
                if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 3:
                    vPrint( 'Info', DEBUGGING_THIS_MODULE, f"  Copying {filepath}…" )
                # Note: shutil.copy2 is the same as copy but keeps metadata like creation and modification times
                shutil.copy2( filepath, state.DESTINATION_FOLDER )
                count += 1
            shutil.copy2( 'Bible.js', state.DESTINATION_FOLDER )
            shutil.copy2( 'Dict.js', state.DESTINATION_FOLDER )
            shutil.copy2( 'referenceOccurrences.js', state.DESTINATION_FOLDER )
            shutil.copy2( 'referenceIndex.js', state.DESTINATION_FOLDER )
            shutil.copy2( 'bibleNavigation.js', state.DESTINATION_FOLDER )
            shutil.copy2( 'KB.js', state.DESTINATION_FOLDER )
            shutil.copy2( 'theme.js', state.DESTINATION_FOLDER )
            count += 7
            for logoFilename in ('oet-logo-wide.png', 'OET-LogoMark-RGB-FullColor.png'): # Linked from the root of generated pages
                shutil.copy2( f'logos/{logoFilename}', state.DESTINATION_FOLDER )
                count += 1
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
                vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"Copied {count:,} stylesheets, scripts and logos into {state.DESTINATION_FOLDER}/." )
        except Exception as e:
            logging.critical( f"Oops, something went wrong copying aux files into {state.DESTINATION_FOLDER}/: {e} with {filepath=}" )

        if state.CREATE_SEARCH_INDEX_FLAG:
            from searchIndex import publishSearch
            publishSearch(state.TEMP_BUILD_FOLDER, state.DESTINATION_FOLDER)
    else:
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"NOT UPDATING the actual {'TEST ' if state.TEST_MODE_FLAG else ''}site{'' if state.UPDATE_ACTUAL_SITE_WHEN_BUILT_FLAG else ' (as requested)'}." )
        if state.TEST_VERSIONS_ONLY:
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
                vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  (because {state.TEST_VERSIONS_ONLY=})" )
        if not state.CREATE_PARALLEL_VERSE_PAGES:
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
                vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  (because no parallel verse pages were built)" )

    return True
# end of createSitePages._createSitePages


def _cleanHTMLFolders( folder:Path, state:State ) -> bool:
    """
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"_cleanHTMLFolders( {folder} )")
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"Cleaning away any existing folders at {folder}/…")

    try: os.unlink( folder.joinpath( 'index.htm' ) )
    except FileNotFoundError: pass
    try: os.unlink( folder.joinpath( 'AllDetails.htm' ) )
    except FileNotFoundError: pass
    try: os.unlink( folder.joinpath( 'About.htm' ) )
    except FileNotFoundError: pass
    try: os.unlink( folder.joinpath( 'News.htm' ) )
    except FileNotFoundError: pass
    try: os.unlink( folder.joinpath( 'OETKey.htm' ) )
    except FileNotFoundError: pass
    if folder == state.TEMP_BUILD_FOLDER or not getattr(state, 'CREATE_SEARCH_INDEX_FLAG', False):
        try: os.unlink( folder.joinpath( 'Search.htm' ) )
        except FileNotFoundError: pass
    if folder == state.TEMP_BUILD_FOLDER:
        for searchFolder in ('search', '.searchRecords'):
            if folder.joinpath(searchFolder).exists():
                shutil.rmtree(folder.joinpath(searchFolder))
    try: shutil.rmtree( folder.joinpath( 'pln/' ) ) # Reading plan pages are always rebuilt
    except FileNotFoundError: pass
    if state.CREATE_PARALLEL_VERSE_PAGES is not None:
        try: shutil.rmtree( folder.joinpath( 'par/' ) )
        except FileNotFoundError: pass
    if folder == state.TEMP_BUILD_FOLDER \
    or not state.REUSE_EXISTING_WORD_PAGES_FLAG: # Leave the existing folders there if we're not rebuilding these reference pages
        try: shutil.rmtree( folder.joinpath( 'lst/' ) )
        except FileNotFoundError: pass
        try: shutil.rmtree( folder.joinpath( 'ilr/' ) )
        except FileNotFoundError: pass
        try: shutil.rmtree( folder.joinpath( 'rel/' ) )
        except FileNotFoundError: pass
        try: shutil.rmtree( folder.joinpath( 'tpc/' ) )
        except FileNotFoundError: pass
        try: shutil.rmtree( folder.joinpath( 'ref/' ) )
        except FileNotFoundError: pass
        try: shutil.rmtree( folder.joinpath( 'app/' ) )
        except FileNotFoundError: pass
        try: shutil.rmtree( folder.joinpath( 'UBS/' ) )
        except FileNotFoundError: pass
        try: shutil.rmtree( folder.joinpath( 'dct/' ) )
        except FileNotFoundError: pass
    for versionAbbreviation in state.allPossibleBibleVersions + ['PLBL','HAP','SOTN','UTN','UHG','UGG','TOSN','TOBD','UBS','HOTTP','THBD','BMM','OBI']:
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 3:
            vPrint( 'Info', DEBUGGING_THIS_MODULE, f"  Removing tree at {folder.joinpath( f'{versionAbbreviation}/' )}/…")
        try: cleanVersionFolder(folder / versionAbbreviation,
                                keepDownloads=folder == state.DESTINATION_FOLDER and versionAbbreviation == 'OET')
        except FileNotFoundError: pass
    return True
# end of createSitePages._cleanHTMLFolders


def _createOETVersionPages( level:int, folder:Path, rvBible, lvBible, state:State ) -> bool:
    """
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"_createOETVersionPages( {level}, {folder}, {rvBible.abbreviation}, {lvBible.abbreviation} )")
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 4:
        dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"{rvBible.discoveryResults['ALL']['haveSectionHeadings']=}" )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 4:
        dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"{lvBible.discoveryResults['ALL']['haveSectionHeadings']=}" )
    createOETSideBySideChapterPages( level+1, folder.joinpath('byC/'), rvBible, lvBible, state )
    createOETBookPages( level+1, folder.joinpath('byDoc/'), rvBible, lvBible, state )

    versionName = state.BibleNames['OET']
    readingLinks = ' · '.join(
        f'<a href="byDoc/{BBB}.htm#Top">{metadataBookName(BBB, "OET")}</a>'
        for BBB in ('JHN', 'MRK', 'GEN', 'PSA')
        if folder.joinpath(f'byDoc/{BBB}.htm').is_file())
    readingLinksHtml = f'<p>Start reading {readingLinks}, or use the reading options below to choose another book.</p>\n' if readingLinks else ''
    indexHtml = f'''<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<h1 id="Top">Open English Translation (OET) – Read Online</h1>
<p>Read the <em>Open English Translation</em>, a freely licensed Bible translation with
the modern-English <b>Readers’ Version</b> and the <b>Literal Version</b> side by side.
Compare the two versions as you read, and follow links from the Literal Version
to explore the original Hebrew, Aramaic, and Greek words.</p>
<p>The OET is an unfinished draft undergoing consistency and accuracy checks.
See the <a href="https://OpenEnglishTranslation.Bible/About/Status/">current project status</a>
or <a href="details.htm#Top">translation and licence details</a>.</p>
{readingLinksHtml}<h2>Choose how to read</h2>
{makeViewNavListParagraph( level, 'OET', 'workIndex', state )}
{state.BY_DOCUMENT_HTML_PARAGRAPH}
'''
# <p class="viewLst">OET <a href="byDoc">By Document</a> <a href="bySec">By Section</a> <a href="byC">By Chapter</a> <a href="details.htm#Top">Details</a></p>
# ''' if rvBible.discoveryResults['ALL']['haveSectionHeadings'] or lvBible.discoveryResults['ALL']['haveSectionHeadings'] else \
# f'''<h1 id="Top">{versionName}</h1>
# {state.BY_DOCUMENT_HTML_PARAGRAPH}
# <p class="viewLst">OET <a href="byDoc">By Document</a> <a href="byC">By Chapter</a> <a href="details.htm#Top">Details</a></p>
# '''
    top = makeTop(level, None, 'site', None, state, metadata=(
        'Open English Translation (OET) – Read Online',
        'Read the Open English Translation (OET) Bible online, with its Readers’ and Literal Versions side by side. Choose a book, chapter or section.'),
        canonicalPath='OET/') \
                    .replace( f'''<a title="{versionName}" href="{'../'*level}OET">OET</a>''', 'OET' )
    filepath = folder.joinpath( 'index.htm' )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( f'''{top}{indexHtml}
{makeBottom( level, None, 'site' )}''' )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"    {len(indexHtml):,} characters written to {filepath}" )
    return True
# end of createSitePages._createOETVersionPages

def _createVersionPages_MP( parameters ):
    """
    Multiprocessing version! (forked children inherit our module-level state copy-on-write)

    Parameter is a 1-tuple containing the version abbreviation.
    Returns the True result from _createVersionPages because changes that a
        child process makes to the inherited state are lost when it exits.
    """
    # fnPrint( DEBUGGING_THIS_MODULE, f"_createVersionPages_MP( {parameters} )" )
    versionAbbreviation, = parameters
    return _createVersionPages( 1, state.TEMP_BUILD_FOLDER.joinpath( f'{versionAbbreviation}/' ), state.preloadedBibles[versionAbbreviation], state )
# end of createSitePages._createVersionPages_MP


def _createSectionPages_MP( parameters ):
    """
    Multiprocessing version! (forked children inherit our module-level state copy-on-write)

    Parameter is a 1-tuple containing the version abbreviation.
    The section lists were already prebuilt sequentially (see the early pass in _createSitePages),
        so each child only reads them and writes that version's own bySec/ pages.
    Returns True because changes that a child process makes to the inherited state are lost when it exits.
    """
    # fnPrint( DEBUGGING_THIS_MODULE, f"_createSectionPages_MP( {parameters} )" )
    versionAbbreviation, = parameters
    createSectionPages( 2, state.TEMP_BUILD_FOLDER.joinpath( f'{versionAbbreviation}/bySec/' ), state.preloadedBibles[versionAbbreviation], state )
    return True
# end of createSitePages._createSectionPages_MP


def _createVersionPages( level:int, folder:Path, thisBible, state:State ) -> bool:
    """
    Create a page for the given Bible version
        that then allows the user to choose by document/section/chapter or display version details
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"_createVersionPages( {level}, {folder}, {thisBible.abbreviation} )")

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 4:
        dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"{thisBible.discoveryResults['ALL']['haveSectionHeadings']=}" )
    createChapterPages( level+1, folder.joinpath('byC/'), thisBible, state )
    createBookPages( level+1, folder.joinpath('byDoc/'), thisBible, state )

    versionName = state.BibleNames[thisBible.abbreviation]
    indexHtml = f'''{f'<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>\n' if 'OET' in thisBible.abbreviation else ''}<h1 id="Top">{versionName}</h1>
{state.BY_DOCUMENT_HTML_PARAGRAPH if thisBible.discoveryResults['ALL']['haveSectionHeadings'] else state.BY_DOCUMENT_NO_SECTIONS_HTML_PARAGRAPH}
{makeViewNavListParagraph( level, thisBible.abbreviation, 'workIndex', state )}
'''
# <p class="viewLst">{thisBible.abbreviation} <a href="byDoc">By Document</a> <a href="bySec">By Section</a> <a href="byC">By Chapter</a> <a href="details.htm#Top">Details</a></p>
# ''' if thisBible.discoveryResults['ALL']['haveSectionHeadings'] else \
# f'''<h1 id="Top">{versionName}</h1>
# {state.BY_DOCUMENT_HTML_PARAGRAPH}
# <p class="viewLst">{thisBible.abbreviation} <a href="byDoc">By Document</a> <a href="byC">By Chapter</a> <a href="details.htm#Top">Details</a></p>
# '''
    top = makeTop(level, None, 'site', None, state, metadata=(
        versionName,
        f'Choose a Bible book to read in {versionName}, or browse the edition by chapter.')) \
                    .replace( f'''<a title="{versionName}" href="{'../'*level}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}">{thisBible.abbreviation}</a>''', thisBible.abbreviation )
    filepath = folder.joinpath( 'index.htm' )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( f'''{top}{indexHtml}{makeBottom( level, None, 'site' )}''' )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"    {len(indexHtml):,} characters written to {filepath}" )
    return True
# end of createSitePages._createVersionPages


def _createOETMissingVersesPage( level:int, buildFolder:Path ) -> bool:
    """
    """
    textHtml = f'''<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<h1>OET Missing Verses page</h1>
<p class="note">The <em>Open English Translation Readers’ Version</em> uses the <b>◘</b> symbol
to indicate places where we intentionally didn’t include the translation of an <b>entire</b> verse.
This is not because we’re trying to trying to hide anything that was in the original scriptures,
but rather it’s because the majority of scholars who’ve studied the ancient manuscripts believe that the verse was added later by a scribe
and most likely was not written by the original author of the document or letter.</p>
<p class="note">It’s clear that the oldest copies of the manuscripts that we have, are not the originals which were first dictated by their authors,
but rather they’re copies made over the next few centuries.
Often, the copyists wanted to fix errors which they believed earlier copyists may have made,
or add additional information that they thought would help the reader.
And then of course, some of them introduced accidental errors of their own,
especially in the New Testament era where scribes often were not professionals.</p>
<p class="note"><small>Note: Your browser back button should return you to your previous page.</small></p>
<p class="note">In the interest of complete transparency, here is a list of the passages that we didn’t include, along with a rough, literal translation of each:</p>
<ul>
<li><a href="byC/JHN_C5.htm#V4">Yohan (John) 5:4</a>: For a messenger of the master went down into the pool and stirred up the water at certain times, and then the one having first stepped in after the stirring of the water was healed from whatever disease he suffered from.</li>
<li><a href="bySec/JHN_S28.htm#V53">Yohan (John) 7:53–8:11</a>: Then each went to his own house. Now Yeshua went to the Mount of Olives. Now early in the morning he came to the temple again, and all the people came to him. Now the scribes and the Pharisees brought a woman caught in adultery, and they placed her in the middle. The priests say to him, testing him in order to have an accusation against him, Teacher, this woman has been caught in the act of adultery. Now in the law, Mosheh (Moses) commanded us to stone such ones, but what do you say now? But Yeshua, having bent down, began to write on the ground with his finger. But when they continued asking him questions, he stood up and said to them, Let the blameless one among you throw a stone at her first. And again, having stooped down, he wrote on the ground with his finger. But each of the Jews went out, beginning with the oldest, so that they all went out, and he was left alone, with the woman being in the midst. And Yeshua, having stood up, said to the woman, Where are they? Did no one condemn you? And she said to him, No one, master. And he said, Neither do I condemn you. Go, from now sin no longer.</li>
<li><a href="byC/MRK_C7.htm#V16">Markos (Mark) 7:16</a>: If anyone has ears to hear, let him hear.</li>
<li><a href="byC/MRK_C9.htm#V44">Markos (Mark) 9:44</a>: where their worm does not end, and the fire is not quenched.</li>
<li><a href="byC/MRK_C9.htm#V46">Markos (Mark) 9:46</a>: where their worm does not end, and the fire is not quenched.</li>
<li><a href="byC/MRK_C11.htm#V26">Markos (Mark) 11:26</a>: But if you do not forgive, neither will your father who is in the heavens forgive your trespasses.</li>
<li><a href="byC/MRK_C15.htm#V28">Markos (Mark) 15:28</a>: And the scripture was fulfilled that says, And he was counted with lawless ones. (<a href="byC/ISA_C53.htm#V12">Isa 53:12</a>)</li>
<li><a href="byC/MAT_C16.htm#V2">Matay/Levi (Matthew) 16:2–3</a>: Evening having come, you say, It will be fair weather, for the sky is red.’ And in early morning, ‘Today will be stormy, for the sky is red, being overcast. You know to interpret the face of the sky, but the signs of the times you are not able.</li>
<li><a href="byC/MAT_C17.htm#V21">Matay/Levi (Matthew) 17:21</a>: But this kind does not go out except by prayer and fasting.</li>
<li><a href="byC/MAT_C18.htm#V11">Matay/Levi (Matthew) 18:11</a>: For the son of man came to save the one that has been lost.</li>
<li><a href="byC/MAT_C23.htm#V14">Matay/Levi (Matthew) 23:14</a>: But woe to you, scribes and Pharisees, hypocrites, for you devour the houses of widows, also for a pretext praying at length. For this reason, you will receive greater judgment.</li>
<li><a href="byC/LUK_C17.htm#V36">Lukas (Luke) 17:36</a>: Two in a field; one will be taken and the other will be left.</li>
<li><a href="byC/LUK_C22.htm#V43">Lukas (Luke) 22:43–44</a>: And a messenger from heaven appeared to him, strengthening him. And being in agony, he was praying more earnestly, and his sweat became like drops of blood falling on the ground.</li>
<li><a href="byC/LUK_C23.htm#V17">Lukas (Luke) 23:17</a>: But he had obligation to release to them one at every feast.</li>
<li><a href="byC/ACT_C8.htm#V37">2 Lukas (Acts) 8:37</a>: And Philip said to him, If you believe from your whole heart, you will be saved. And answering he said, I believe in messiah, the son of God.</li>
<li><a href="byC/ACT_C15.htm#V34">2 Lukas (Acts) 15:34</a>: But it seemed good to Silas for them to remain there, so only Yudas travelled.</li>
<li><a href="byC/ACT_C24.htm#V6">2 Lukas (Acts) 24:6–8</a>: and we wanted to judge him according to our law, but Lysias, the chiliarch, coming with much force, took him away from our hands, commanding his accusers to come to you.</li>
<li><a href="byC/ACT_C28.htm#V29">2 Lukas (Acts) 28:29</a>: And when he had said these things, the Jews went away, having a great dispute among themselves.</li>
<li><a href="byC/ROM_C16.htm#V24">Romans 16:24</a>: The grace of our master Yeshua the messiah be with all of you. Amen.</li>
</ul>
'''
    top = makeTop(level, None, 'site', None, state, metadata=(
        'Why some verses are omitted in the OET Readers’ Version',
        'Learn what the ◘ symbol means in the Open English Translation and how manuscript differences affect verse numbering.')) \
                    .replace( f'''<a title="OET" href="{'../'*level}OET">OET</a>''', 'OET' )
    filepath = buildFolder.joinpath( 'missingVerses.htm' )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( f'''{top}{textHtml}{makeBottom( level, None, 'site' )}''' )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"    {len(textHtml):,} characters written to {filepath}" )
    return True
# end of createSitePages._createOETMissingVersesPage


def _createDetailsPages( level:int, buildFolder:Path, state:State ) -> bool:
    """
    Creates and saves details (copyright, licence, etc.) pages for each version
        plus a summary page of all the versions.
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"_createDetailsPages( {level}, {buildFolder}, {state.BibleVersions} )" )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"\nCreating {'TEST ' if state.TEST_MODE_FLAG else ''}details pages for {len(state.BibleVersions)} versions (plus All Details page)…" )

    allDetailsHTML = ''
    detailsVersions = ['OET'] + list(state.preloadedBibles) + ['SOTN','TOBD','UBS','HOTTP','THBD','PLBL','HAP','BMM','OBI']
    # The grammars are reference resources, so include them even when a reduced build omits UTN.
    grammarIndex = detailsVersions.index('UTN') + 1 if 'UTN' in detailsVersions else len(detailsVersions)
    detailsVersions[grammarIndex:grammarIndex] = ['UHG','UGG']
    detailsVersions = list(dict.fromkeys('TOBD' if version == 'TTN' else version for version in detailsVersions))
    for versionAbbreviation in detailsVersions:
        versionName =  state.BibleNames[versionAbbreviation]

        if 'OET' not in versionAbbreviation and versionAbbreviation not in ('TOBD',): # (OET has no BibleLocation, and TOBD's is a dictionary, not a Bible)
            if versionAbbreviation in state.BibleLocations:
                # Do some preparation for creating the details pages
                if 'eBible' in state.BibleLocations[versionAbbreviation]:
                    # This code scrapes info from eBible.org copr.htm files, and hence is very fragile (susceptible to upstream changes)
                    with open( os.path.join(state.BibleLocations[versionAbbreviation], 'copr.htm'), 'rt', encoding='utf-8' ) as coprFile:
                            fullCoprText = coprFile.read()
                    ixStart = fullCoprText.index( '''<p align="center"><a href='copyright.htm'>''' ) + 42
                    ixEnd = fullCoprText.index( '</a>', ixStart )
                    actualCoprText = fullCoprText[ixStart:ixEnd]
                    # print( f"  {ixStart=} {ixEnd=} '{actualCoprText}'")
                    state.detailsHtml[versionAbbreviation]['copyright'] = \
                            state.detailsHtml[versionAbbreviation]['copyright'].replace( '(coming)', actualCoprText ) \
                                    .replace( '© ©', '©' ).replace( 'Copyright © Public Domain', 'Public Domain' )
                    if 'Public Domain' in actualCoprText:
                            state.detailsHtml[versionAbbreviation]['licence'] = \
                            state.detailsHtml[versionAbbreviation]['licence'].replace( '(coming)', 'Public Domain' )
                    elif 'creativecommons.org/licenses/by-sa/4.0' in actualCoprText:
                            state.detailsHtml[versionAbbreviation]['licence'] = \
                            state.detailsHtml[versionAbbreviation]['licence'].replace( '(coming)', '<a href="https://CreativeCommons.org/licenses/by-sa/4.0/">Creative Commons Attribution Share-Alike license 4.0</a>' )
                    else: dPrint( 'Info', DEBUGGING_THIS_MODULE, f"  Unrecognised eBible {versionAbbreviation} copyright: '{actualCoprText}'")
                    state.detailsHtml[versionAbbreviation]['acknowledgements'] = \
                            state.detailsHtml[versionAbbreviation]['acknowledgements'].replace( '(coming)',
                                'Thanks to <a href="https://eBible.org/Scriptures/">eBible.org</a> for supplying the USFM files' )
                elif '/TXT/' in state.BibleLocations[versionAbbreviation]:
                    state.detailsHtml[versionAbbreviation]['acknowledgements'] = \
                            state.detailsHtml[versionAbbreviation]['acknowledgements'].replace( '(coming)',
                                'Thanks to <a href="https://www.BibleSuperSearch.com/bible-downloads/">BibleSuperSearch.com</a> for supplying the source file' )

        topHtml = makeTop(level+1, versionAbbreviation, 'details', 'details.htm', state, metadata=(
            f'{versionName} — edition details',
            f'Find the provenance, acknowledgements and copyright information for {versionName}.')) \
                .replace( f'''<a title="{state.BibleNames[versionAbbreviation]}" href="__LEVEL__{BibleOrgSysGlobals.makeSafeString(versionAbbreviation)}/details.htm#Top">{versionAbbreviation}</a>''',
                            f'''<a title="Up to {state.BibleNames[versionAbbreviation]}" href="__LEVEL__{BibleOrgSysGlobals.makeSafeString(versionAbbreviation)}/">↑{versionAbbreviation}</a>''' )

        extraHTML = f'''<h2>Key to T4T Abbreviations</h2>
<p class="note">See key and more information <a href="__LEVEL__T4T/byDoc/FRT.htm#Top">here</a>.</p>
''' if versionAbbreviation == 'T4T' else ''

        aboutLink = f'<a href="__LEVEL__{versionAbbreviation}/">{versionAbbreviation}</a>' \
                        if versionAbbreviation=='OET' or versionAbbreviation in state.preloadedBibles else versionAbbreviation
        if versionAbbreviation in ('UHG','UGG'):
            aboutLink = f'<a href="__LEVEL__ref/{versionAbbreviation}/index.htm#Top">{versionAbbreviation}</a>'
        detailsHtml = f'''{extraHTML}<h2>About the ‘{aboutLink}’</h2>{state.detailsHtml[versionAbbreviation]['about']}
<h2>Copyright</h2>{state.detailsHtml[versionAbbreviation]['copyright']}
<h2>Licence</h2>{state.detailsHtml[versionAbbreviation]['licence']}'''
        if 'acknowledgements' in state.detailsHtml[versionAbbreviation]:
            detailsHtml = f'''{detailsHtml}
<h2>Acknowledgements</h2>{state.detailsHtml[versionAbbreviation]['acknowledgements']}'''
        if 'notes' in state.detailsHtml[versionAbbreviation]:
            detailsHtml = f'''{detailsHtml}
<h2>Notes</h2>{state.detailsHtml[versionAbbreviation]['notes']}'''

        if state.TEST_MODE_FLAG and versionAbbreviation in state.selectedVersesOnlyVersions:
            # Add a list of links to verses containing this version
            selectedVerseLinksList = [f'<a href="__LEVEL__par/{BBB}/C{C}V{V}.htm#{versionAbbreviation}">{bookAbbreviation( BBB, versionAbbreviation, titleCase=True )} {C}:{V}</a>' for BBB,C,V in state.preloadedBibles[versionAbbreviation]]
            detailsHtml = f'''{detailsHtml}
<h2>Available selections</h2>
<p class="rem">The following parallel verse pages feature this version:</p>
<p class="selectedLinks">{' '.join(selectedVerseLinksList)}</p>'''

        if versionAbbreviation == 'BMM' and 'sectionsWithMaps' in vars(state): # Won't exist if no section pages processed
            # List section pages with maps
            BBBMapLinkParagraphs = []
            for BBB in state.sectionsWithMaps:
                BBBMapLinks = [f'<a href="__LEVEL__OET/bySec/{BBB}_S{n}.htm#BMM">S{n}</a>' for n in state.sectionsWithMaps[BBB]]
                BBBMapLinkHtml = f'''<p class="selectedLinks"><b>{BBB}</b>: {' '.join(BBBMapLinks)}</p><!--selectedLinks-->'''
                BBBMapLinkParagraphs.append( BBBMapLinkHtml )
            if BBBMapLinkParagraphs:
                assert not detailsHtml.endswith( '\n' )
                detailsHtml = f'''{detailsHtml}
<h2>Available selections</h2>
<p class="note">The following <em>OET</em> section pages feature maps at the bottom:</p>
{NEWLINE.join( BBBMapLinkParagraphs )}'''

        if versionAbbreviation == 'OBI' \
        and ('sectionsWithImages' in vars(state) or 'chaptersWithImages' in vars(state) or 'versesWithImages' in vars(state)):
            detailsHtml = f'''{detailsHtml}
<h2>Available selections</h2>'''
            if 'sectionsWithImages' in vars(state) and state.sectionsWithImages: # List section pages with images
                BBBImageLinkParagraphs = []
                for BBB in state.sectionsWithImages:
                    BBBImageLinks = [f'<a href="__LEVEL__OET-RV/bySec/{BBB}_S{n}.htm#Top">S{n}</a>' for n in state.sectionsWithImages[BBB]]
                    BBBImageLinkHtml = f'''<p class="selectedLinks"><b>{BBB}</b>: {' '.join(BBBImageLinks)}</p><!--selectedLinks-->'''
                    BBBImageLinkParagraphs.append( BBBImageLinkHtml )
                if BBBImageLinkParagraphs:
                    assert not detailsHtml.endswith( '\n' )
                    detailsHtml = f'''{detailsHtml}
<p class="note">The following <b>section pages</b> feature pictures near the top:</p>
{NEWLINE.join( BBBImageLinkParagraphs )}'''
            if 'chaptersWithImages' in vars(state) and state.chaptersWithImages: # List chapter pages with images
                BBBImageLinkParagraphs = []
                for BBB in state.chaptersWithImages:
                    BBBImageLinks = [f'<a href="__LEVEL__OET-RV/byC/{BBB}_C{C}.htm#Top">C{C}</a>' for C in state.chaptersWithImages[BBB]]
                    BBBImageLinkHtml = f'''<p class="selectedLinks"><b>{BBB}</b>: {' '.join(BBBImageLinks)}</p><!--selectedLinks-->'''
                    BBBImageLinkParagraphs.append( BBBImageLinkHtml )
                if BBBImageLinkParagraphs:
                    assert not detailsHtml.endswith( '\n' )
                    detailsHtml = f'''{detailsHtml}
<p class="note">The following <b>chapter pages</b> feature pictures near the top:</p>
{NEWLINE.join( BBBImageLinkParagraphs )}'''
            if 'versesWithImages' in vars(state) and state.versesWithImages: # List parallel verse pages with images
                BBBImageLinkParagraphs = []
                for BBB in state.versesWithImages:
                    BBBImageLinks = [f'<a href="__LEVEL__par/{BBB}/C{C}V{V}.htm#OET">{C}:{V}</a>' for C,V in state.versesWithImages[BBB]]
                    BBBImageLinkHtml = f'''<p class="selectedLinks"><b>{BBB}</b>: {' '.join(BBBImageLinks)}</p><!--selectedLinks-->'''
                    BBBImageLinkParagraphs.append( BBBImageLinkHtml )
                if BBBImageLinkParagraphs:
                    assert not detailsHtml.endswith( '\n' )
                    detailsHtml = f'''{detailsHtml}
<p class="note">The following <b>parallel verse pages</b> feature pictures near the top:</p>
{NEWLINE.join( BBBImageLinkParagraphs )}'''

        assert not detailsHtml.startswith( '\n' )
        assert not detailsHtml.endswith( '\n' )
        if 'OET' in versionAbbreviation:
            detailsHtml = f'''<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="__LEVEL__oet-logo-wide.png" alt="OET wide logo"></a>
{detailsHtml}
<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img src="__LEVEL__OET-LogoMark-RGB-FullColor.png" alt="OET logo mark" height="60" style="float:right; margin-left:15px;"></a>
<h2>‘Missing’ verses</h2>
<p class="note">For a list of verses which are not included in the <em>OET</em>, see our <a href="__LEVEL__OET/missingVerses.htm#Top">‘missing’ verses page</a>.</p>'''

        bodyHtml = f'''<!--_createDetailsPages--><h1 id="Top">{versionName} Details</h1>
{detailsHtml.replace('__LEVEL__','../'*(level+1))}<hr style="width:45%;margin-left:0;margin-top: 0.3em">
<p class="note">See details for <a title="All versions’ details" href="../AllDetails.htm#Top">ALL</a> included translations and reference materials.</p>
'''

        # Also append to the 'ALL DETAILS' page which goes at the top level (so some links have to be adjusted)
        allDetailsHTML = f'''{allDetailsHTML}{'\n' if allDetailsHTML else ''}{'<hr style="width:80%;margin-left:0;margin-top: 0.3em">' if allDetailsHTML else ''}<h2 id="{versionAbbreviation}">{versionName}</h2>
{detailsHtml.replace('h2','h3').replace('__LEVEL__','../'*level)}''' # .replace('href="../par/','href="par/').replace('href="../OET','href="OET')

        html = f"{topHtml}{bodyHtml}{makeBottom( level+1, versionAbbreviation, 'details' )}"
        assert checkHtml( f'{versionAbbreviation} details', html )

        versionFolder = buildFolder.joinpath( f'{versionAbbreviation}/' )
        try: os.makedirs( versionFolder )
        except FileExistsError: pass # they were already there

        filepath = versionFolder.joinpath( 'details.htm' )
        assert not filepath.is_file(), f"{filepath=}" # Check that we're not overwriting anything
        with open( filepath, 'wt', encoding='utf-8' ) as htmlFile:
            htmlFile.write( html )
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
            vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  {len(html):,} characters written to {filepath}" )

    # Make a summary page with details for all versions
    topHtml = makeTop(level, None, 'AllDetails', 'details.htm', state, metadata=(
        'Bible editions and study resources — sources and copyright',
        'Find the source, copyright and attribution information for the Bible editions and study resources used on Open Bible Data.'))
            # .replace( f'''<a title="{state.BibleNames[versionAbbreviation]}" href="{'../'*(level+1)}{BibleOrgSysGlobals.makeSafeString(versionAbbreviation)}/details.htm#Top">{versionAbbreviation}</a>''',
            #             f'''<a title="Up to {state.BibleNames[versionAbbreviation]}" href="{'../'*(level+1)}{BibleOrgSysGlobals.makeSafeString(versionAbbreviation)}/">↑{versionAbbreviation}</a>''' )
    html = f'''{topHtml}<h1 id="Top">Details for all versions</h1>
<p class="note">If you’re the copyright owner of a Bible translation and would like to see it listed on this site,
  please contact us at <b>Freely</b> dot <b>Given</b> dot <b>org</b> (at) <b>gmail</b> dot <b>com</b>.</p>
<p class="note"><small>Although the <em>Open Bible Data</em> project is designed to showcase and make use of open-licenced Biblical materials,
  many commercial businesses <a href="https://SellingJesus.org/">copyright</a> their Bible translations and other materials in order to restrict sites like this from being able to use them.
  So although we don’t consider their materials to be very useful here (and new, high-quality, open-licenced materials are currently being developed to replace them),
  we have included some of their verses on a few of our parallel verse pages just for interest and for comparison, so you’ll find their copyright details below.</small></p>
{allDetailsHTML}<hr style="width:45%;margin-left:0;margin-top: 0.3em">
<p class="note">See the <a href="http://bibles.wikidot.com/timeline">WikiDot Bible Translation Timeline</a> for a list of many of the above Bible versions (plus many others).</p>
<p class="rem"><small>So far we’ve only had one translation organisation refuse to allow us to display their work on our <a href="par/MRK/C1V1.htm#Top">parallel verse pages</a> (designed to help Bible students and Bible translators compare versions)
and that is the <a href="https://www.easyenglish.bible/about-easyenglish/">Easy English Bible</a> who twice refused our application (without giving any reason) despite their translation being developed with donations from the public.
Sadly, this is the current state of the Bible translation world as discussed over at <a href="https://sellingjesus.org/articles/copyright-jesus-command-to-freely-give">SellingJesus.org</a>
and what we hope to start to change with this <b>free and open <em>Open English Translation</em> development</b>.</small></p>{makeBottom( level, None, 'AllDetails' )}'''
    assert checkHtml( 'AllDetails', html )

    filepath = buildFolder.joinpath( 'AllDetails.htm' )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as htmlFile:
        htmlFile.write( html )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  {len(html):,} characters written to {filepath}" )
# end of createSitePages._createDetailsPages


def _createSearchPage( level:int, buildFolder:Path, state:State ) -> bool:
    """
    Creates and saves the OBD search page.

    Search data is generated from source records as part of this build.
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"_createSearchPage( {level}, {buildFolder}, {state.BibleVersions} )" )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"\nCreating {'TEST ' if state.TEST_MODE_FLAG else ''}search page…" )

    from searchPage import searchBody
    searchHTML = (searchBody(state.searchManifest) if state.CREATE_SEARCH_INDEX_FLAG
                  else '<h1 id="Top">Search</h1><p>Search indexing is disabled for this build. <a href="OET/byC/">Browse books and chapters</a>.</p>')
    topHtml = makeTop(level, None, 'search', None, state, metadata=(
        'Search the Bible | Open Bible Data',
        'Search Bible text and study resources by reference, English word, Hebrew or Greek on Open Bible Data.'
        if state.CREATE_SEARCH_INDEX_FLAG else 'Search is disabled in this build. Browse Bible books and chapters instead.')) \
                .replace( '</head>', ('''  <link rel="stylesheet" href="Search.css">
  <script type="module" src="search.js"></script>
</head>''' if state.CREATE_SEARCH_INDEX_FLAG else '</head>'))
    html = f'''{topHtml}{searchHTML}
<p class="note"><small>OBD pages last rebuilt: {date.today()} (OET {state.OET_VERSION_NUMBER_STRING})</small></p>{makeBottom( level, None, 'search' )}'''
    assert checkHtml( 'Search', html )
    if state.CREATE_SEARCH_INDEX_FLAG:
        html = html.replace('href="Search.css"', f'href="{state.searchClient}Search.css"') \
                   .replace('src="search.js"', f'src="{state.searchClient}search.js"')

    filepath = buildFolder.joinpath( 'Search.htm' )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as htmlFile:
        htmlFile.write( html )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  {len(html):,} characters written to {filepath}" )
# end of createSitePages._createSearchPage


def _createAboutPage( level:int, buildFolder:Path, state:State ) -> None:
    """
    Creates and saves the About OBD page.
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"_createAboutPage( {level}, {buildFolder}, {state.BibleVersions} )" )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"Creating {'TEST ' if state.TEST_MODE_FLAG else ''}about page…" )

    aboutHTML = f'''<h1 id="Top">About {state.SITE_NAME}</h1>
<p class="about">{state.SITE_NAME} ({state.SITE_ABBREVIATION} {state.OBD_PROGRAM_VERSION_NUMBER_STRING}) is a large set of static webpages (just under 4.4 million of them) created for several main reasons:</p>
<ol>
<li>As a way to <b>showcase the <em>Open English Translation</em></b> of the Bible which is designed to be read with the <em>Readers’ Version</em> and the very <em>Literal Version</em> side-by-side.
    (Most existing Bible apps don’t allow for this.)
    Also, the <em>OET</em> renames some Bible ‘books’ and places them into a different order,
        and even modernises terminology like ‘Old Testament’ and ‘New Testament’
            with ‘The Hebrew Scriptures’ and ‘The Messianic Update’.</li>
<li>To <b>showcase how <em>OET-RV</em> section headings are formatted</b> so as not to break the flow of the text.
    Section headings are available as a help to the reader, but were not in the original manuscripts,
        and the original flow of the text was not designed to be arbitrarily divided into sections.</li>
<li>To <b>promote other open-licenced Bible translations</b>, including those developed as resources for Bible translators themselves. We believe that God’s message should be freely available to all.</li>
<li>As a way to <b>showcase open-licenced Bible datasets</b>.
    Hence every word in the <em>OET-LV</em> is linked to the Greek word that they are translated from.
    In addition, most pronouns like ‘he’ or ‘she’ are linked to the earlier referrents in the text.</li>
<li>For the <b>comparison and evaluation of the history and quality and distinctives of various Bible translations</b>.
    So on the parallel verse pages, you can track Biblical wording right from the Biblical Hebrew or Greek,
        then up through the Latin (near the bottom of the page) and then Wycliffe’s and Tyndale’s early English translations,
        then right up through more modern translations all the way back up to the <em>OET</em> at the top.</li>
<li>We try to <b>downplay chapter and verse divisions</b>, and encourage readers to read narratives as narratives and letters as letters—would
        you take a letter or email from your mother, draw lines through it to divide it into random sections/chapters,
        and then read different sections on different days?</li>
</ol>
<p class="about">You might especially note the following features:</p>
<ul>
<li>Our <b>Related passage view</b> shows the <em>OET-RV</em> by section,
        along with any other parallel or related sections,
        and then with all the cross-references expanded underneath that.</li>
<li>Our <b>Parallel verse view</b> shows individual <em>OET</em> verses at the top,
        but if you’re interested in English Bible translation history,
        go to the bottom of the page (and then scroll up through any Study Notes) until you find the original language (Hebrew or Greek) versions.
    Then work your way upwards, through the Latin to the Wycliffe and Tyndale translations,
        and then other early English translations until you see that English spelling becomes standardised with the proliferation of mass-produced books by the time of the 1769 revision of the KJB.
    As you work upwards in chronological order, it’s fascinating to see two things:
    <ol>
    <li>how spelling in early English books was phonetic (sounding out the words) and quite variable
            <small>(and so we try to help you with a conversion to modern English in parentheses)</small>, and</li>
    <li>how translators often reused phrases from earlier English translations, but other times chose to disagree.</li>
    </ol></li>
<li>Our <b>Interlinear verse view</b> shows word-for-word interlinear and reverse-interlinear views of the <em>OET</em> and the original languages.</li>
<li>Our <b>Search page</b> allows you to search for English, Latin, Hebrew, and Greek words.</li>
<li>On the negative side, note that <b>our Old Testament pages are still much less developed than our New Testament ones</b>—both a still very much a work-in-progress, but for the Old Testament, we're still waiting for corrections from some of our partners before we can improve our own side more.</li>
</ul>
<p class="about">We would welcome any others who would like to contribute open datasets or code to this endeavour.
    Please contact us at <b>Freely</b> dot <b>Given</b> dot <b>org</b> (at) <b>gmail</b> dot <b>com</b>.
    We consider this {state.SITE_ABBREVIATION} project to be part of the very first stage of contributing to the development of an open-licensed Bible-study app
        to rival the commercial ones (like ‘Logos’—not the plural of ‘logo’).</p>
<p class="about">You’ll possibly notice that not many large, commercial Bible translations are included in these pages because of their strict limits on the use of their texts.
    We highly recommend that our readers find better translations that are more influenced by discipleship priorities, and less by finances.
    <small>(See <a href="https://SellingJesus.org/">SellingJesus.org</a> if you want to learn more about commercialism of Christian publications.)</small></p>
<p class="about"><b>Acknowledgement</b>: The overall design of the site was influenced by <a href="https://BibleHub.com/">BibleHub.com</a>
        and their <a href="https://OpenBible.com/">OpenBible.com</a> which have many features that we like
        (and likely many overlapping goals).</p>
<h3>Technical details</h3>
<p class="about">These pages are created by a Python program that takes the open-licenced resources and combines them in different ways on different pages.
    The program is still being developed, and hence this site (or this part of the site), is still at the prototype stage,
        especially with respect to navigation around the pages which is still being improved.</p>
<p class="about">Also, several Bible ‘books’ are not yet included because no draft of that <em>OET</em> book is available yet,
    so you might find some dead links, i.e., “Page Not Found” errors, that will eventually be filled out.</p>
<p class="about">If you are the copyright owner of a Bible translation or a relevant dataset and would like to see it listed on this site,
        please contact us at <b>Freely</b> dot <b>Given</b> dot <b>org</b> (at) <b>gmail</b> dot <b>com</b>.</p>
<p class="about">The source code for the Python program that produces these pages can be found at <a href="https://github.com/Freely-Given-org/OpenBibleData">GitHub.com/Freely-Given-org/OpenBibleData</a>.
    You can also advise us of any errors by clicking on <em>New issue</em> <a href="https://GitHub.com/Freely-Given-org/OpenBibleData/issues">here at GitHub</a> and telling us the problem.</p>'''
    topHtml = makeTop(level, None, 'about', None, state, metadata=(
        f'About {state.SITE_NAME}',
        'Learn why Open Bible Data was created and how its Bible translations and study tools support readers and translators.'))
    html = f'''{topHtml}
{aboutHTML}
<p class="note"><small>Last rebuilt: {date.today()} (with OET {state.OET_VERSION_NUMBER_STRING}) by {PROGRAM_NAME_VERSION}</small></p>
{makeBottom( level, None, 'about' )}'''
    assert checkHtml( 'About', html )

    filepath = buildFolder.joinpath( 'About.htm' )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as htmlFile:
        htmlFile.write( html )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  {len(html):,} characters written to {filepath}" )
# end of createSitePages._createAboutPage


def _createNewsPage( level:int, buildFolder:Path, state:State ) -> None:
    """
    Creates and saves the OBD News page.
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"_createNewsPage( {level}, {buildFolder}, {state.BibleVersions} )" )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"Creating {'TEST ' if state.TEST_MODE_FLAG else ''}news page…" )

    newsHTML = f'''<h1 id="Top">{state.SITE_NAME} News</h1>
<p class="about">Recent {state.SITE_NAME} ({state.SITE_ABBREVIATION}) site developments:</p>
<ul>
<li><b>2026-Dec-8</b>: We added four different <a href="{'../'*level}pln/">annual Bible reading plans</a> to the site.</li>
<li><b>2026-Oct-17</b>: We fixed the annoying tendency of detecting a left/right (previous/next page) scroll when trying to do a vertical (up/down) scroll on a page.</li>
<li><b>2026-Oct-1</b>: We added <a href="{'../'*level}GHT/"><em>Garth’s Hyper-literal Translation</em></a> as a helpful tool to look into the New Testament Greek.</li>
<li><b>2026-Sep-19</b>: We added a more concise <a href="{'../'*level}lst/MRK/C1V1.htm#Top">‘simple verse list’</a> mode to display a list of verses with less formatting and whitespace, for easier comparisons of renderings (and probably easier copying/pasting as well).</li>
<li><b>2026-Sep-5</b>: We added a pop-up settings panel to these pages, that now includes a DARK mode, plus LARGE-PRINT and other options, with more options & improvements likely to come as well.</li>
<li><b>2026-Aug-25</b>: We now include a preliminary draft of unfoldingWord’s <a href="{'../'*level}ref/UHG">Hebrew</a> and <a href="{'../'*level}ref/UGG">Greek</a> grammars in our <a href="{'../'*level}ref">extensive reference section</a>.</li>
<li><b>2026-Aug-10</b>: We now have a <b>COMPLETE draft</b> of the <em>OET-RV</em> for you to make use of (as we move on to consistency and accuracy checks and updates).</li>
<li><b>2026-July-6</b>: In cooperation with <a href="https://OpenBibleImages.org">OpenBibleImages.org</a>, we’ve tested some images on <em>OET-RV</em> and parallel verse pages.</li>
<li><b>2026-Mar-28</b>: We added the <a href="{'../'*level}SOTN/details.htm#Top">SIL Open Translator’s notes</a> to our parallel verse pages for the Messianic Update (NT) books and nine books from the Hebrew Scriptures (OT).</li>
<li><b>2024-Apr-20</b>: We added the <a href="{'../'*level}AICNT">AI Critical New Testament</a> (AICNT), mainly so that we can start to evaluate (on our <a href="{'../'*level}par/MRK/C1V1.htm#AICNT">Parallel Pages</a>) how well current, so-called ‘AI’ technologies might affect the Bible translation world.</li>
<li><b>2024-Feb-15</b>: We added <a href="{'../'*level}rel/">Related Passages pages</a>—displaying related passages side-by-side, e.g., <a href="{'../'*level}rel/MRK/MRK_S3.htm#Top">here</a> (if you have a wide screen).</li>
</ul>
<p class="about">If you are the copyright owner of a Bible translation or a relevant dataset and would like to see it listed on this {state.SITE_ABBREVIATION} site,
        please contact us at <b>Freely</b> dot <b>Given</b> dot <b>org</b> (at) <b>gmail</b> dot <b>com</b>.</p>
<p class="about">The source code for the Python program that produces these pages can be found at <a href="https://github.com/Freely-Given-org/OpenBibleData">GitHub.com/Freely-Given-org/OpenBibleData</a>.
    You can also advise us of any errors by clicking on <em>New issue</em> <a href="https://GitHub.com/Freely-Given-org/OpenBibleData/issues">here at GitHub</a> and telling us the problem.</p>'''
    topHtml = makeTop(level, None, 'news', None, state, metadata=(
        f'{state.SITE_NAME} news',
        'Read updates about the Bible texts, study resources and features on Open Bible Data.'))
    html = f'''{topHtml}
{newsHTML}
{makeBottom( level, None, 'news' )}'''
    assert checkHtml( 'News', html )

    filepath = buildFolder.joinpath( 'News.htm' )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as htmlFile:
        htmlFile.write( html )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  {len(html):,} characters written to {filepath}" )
# end of createSitePages._createNewsPage


def _createOETKeyPage( level:int, buildFolder:Path, state:State ) -> None:
    """
    Creates and saves the About OBD page.
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"_createOETKeyPage( {level}, {buildFolder}, {state.BibleVersions} )" )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"Creating {'TEST ' if state.TEST_MODE_FLAG else ''}OET Key page…" )

    keyHTML = f'''<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<h1 id="Top">Key to the <em>Open English Translation</em></h1>
<p class="note">The <em>Open English Translation of the Bible</em> (currently at {state.OET_VERSION_NUMBER_STRING}) is not tied to tradition (and especially not to traditional mistakes or misunderstandings) so it has a number of changes from older and from more common Bible translations.</p>
<p class="note">We also aim to educate our readers better about how our Bibles get to us and we have many different kinds of links on the site, so that’s a second reason why it differs from usual, and hence requires this key to explain some of the features.</p>
<p class="note">Note that the <em>OET</em> is being drafted with UK spelling and so we favour those editions on this site, but an edition will also be produced in the future with US spellings (plus any necessary wording changes).</p>
<h1>The Hebrew Scriptures <small>(Old Testament)</small><sup>*</sup></h1>
<p class="note">We are experimenting in the <em>OET-RV</em> with marking parallel Hebrew poetry lines with the symbol <b><span class="parr">≈</span></b>.
    English tends to use rhyming for poetry (and rap is <em>extreme</em> rhyming),
    but we can also use things like shorter line/sentence lengths instead.
<a href="https://en.wikipedia.org/wiki/Biblical_poetry">Hebrew poetry</a> tends to use parallelism—shortish pairs of lines where the second line might say almost the same thing using synonyms, etc., or it might say the opposite thing (or it might just conclude the thought/argument).
Wherever, we believe that we have a retelling of almost the same thought in poetry, we try to assist the reader to see this by preceding the second line with the <span class="parr">≈</span> character (the mathematical ‘approximately equal’ sign).</p>
<p class="note">More to come...</p>
<p class="footnote"><b><sup>*</sup></b> The <em>OET</em> avoids the word ‘Testament’ because it’s not used in modern English (except perhaps by lawyers),
    plus we dislike ‘Old’ and ‘New’ because ‘new’ might (wrongly) imply that the ‘old’ is no longer required.
    Note that the terms ‘Old Testament’ and ‘New Testament’ don’t occur in any ancient manuscripts.</p>
<h1>The Messianic Update <small>(New Testament)</small></h1>
<p class="note">Still coming...</p>
<h1>The <em>OET Literal Version</em></h1>
<p class="note">The <em>OET-LV</em> aims to be a word-for-word correspondence with the original source manuscripts (mostly Hebrew and Greek),
    although with the word-order revised to make it easier for English readers to understand.</p>
<p class="note">In order to be as transparent to our readers as possible, we use various text formats to indicate various decisions that have been made.
    The following are the various text formats in the <em>OET-LV</em>:</p>
<ul>
    <li><b>Sample</b>: ‘<span class="untr">the</span>’ <b>represents</b> words in the original language which usually remain untranslated in English.
        The Greek case-marker/definite-article is a common example of this because it would be quite unnatural to say something like ‘said to the Peter’ in English.
        The Hebrew direct-object-marker ‘<span class="untr">DOM</span>’ is another example of a word not required to be translated into English.
        However, we want to highlight to our readers the original language words which are being dropped from the <em>OET</em> literal translation.</li>
    <li><b>Sample</b>: ‘<span class="addArticle">the</span>’ <b>represents</b> articles (like ‘a’, ‘the’, ‘some’) that weren’t in the original language but which had to be added to make the English sound natural.</li>
    <li><b>Sample</b>: ‘<span class="addCopula">is</span>’ <b>represents</b> a helping word known as a <b>copula</b> (like ‘is’, ‘was’, ‘are’) that the original language doesn’t have but which had to be added to make the English make sense.</li>
    <li><b>Sample</b>: ‘<span class="addDirectObject">the sheep</span>’ <b>represents</b> a word we had to add because the English verb is transitive and requires a direct object, even if the original didn’t (perhaps because it was elided, i.e., omitted the second time rather than being repeated).
        For example, you can say ‘Jesus wept’ (intransitive verb), but ‘Jesus told’ (transitive verb) is incomplete in English, so we might need to add ‘<span class="addDirectObject">him</span>’.</li>
    <li><b>Sample</b>: ‘the <span class="addExtra">thing</span>’ or ‘the <span class="addExtra">one</span>’ <b>represents</b> words that weren’t in the original language but which had to be added to make the English make sense,
        e.g., ‘the <span class="addExtra">ones</span> who went’. (Depending on the context, the missing word could have been ‘<span class="addExtra">people</span>’, ‘<span class="addExtra">men</span>’, or even something like ‘<span class="addExtra">donkeys</span>’.)</li>
</ul>
<p class="note">More coming...</p>
<p class="note"><small><b>Note</b>: Most other literal English versions don’t indicate these kinds of changes to their readers, even though they’ve also had to make them.</small></p>
<h1>The <em>OET Readers’ Version</em></h1>
<p class="note">The <em>OET-RV</em> aims to be a easy-to-read-and-understand modern-Englishword <em>translation</em> of the original source manuscripts (mostly Hebrew and Greek).
    It’s NOT intended to be a ‘paraphrase’, although any decent translation does require the rephrasing of original segments for a range of linguistic and cultural reasons
    (since our aim is for the message of the original writers to be understood as much as possible).</p>
<ul>
    <li><b>Sample</b>: ‘<span class="RVadd">two</span>’ <b>represents</b> English words that the translators have added to help or remind the readers,
        e.g., ‘the <span class="RVadd">two</span> brothers’).</li>
    <li><b>Sample</b>: ‘<span class="updatedMeasure">two thousand litres</span>’ marks a measurement that has been expressed in updated units to help modern readers.</li>
    <li><b>Sample</b>: ‘<span class="addReferent">David</span>’ <b>is used when</b> a pronoun (like ‘he’, ‘it’, ‘you’, or ‘those’) is replaced with its referent,
            i.e., the person(s) or object(s) being referred to.
        There are several reasons why this might be done, but the main two are:
        <ol>
        <li>The addition of a section heading (or even sometimes, a paragraph) which means that the reader might jump in at that point, not having read the previous context.</li>
        <li>Differences in sentence and discourse structure between modern-English and the original languages</li>
        </ol>
        It should be noted that well over 99% of these substitutions are quite obvious,
            however there are some cases where the original is technically ambiguous, but it seems clear who or what is the referent.
        If it’s not clear, we will either try to make the best decision, or else, leave it ambiguous for the reader.</li>
    <li><b>Sample</b>: ‘<span class="addPronoun">she</span>’ <b>is used when</b> a pronoun is used instead of the full form,
        e.g., ‘<span class="addPronoun">it</span>’ instead of ‘the white horse’. This is usually done to adhere to the norms of English fluency.</li>
    <li><b>Sample</b>: ‘<span class="addReword">But</span>’ <b>is used when</b> a word, phrase, or clause is reworded so there's no longer a close match to the original words,
        e.g., ‘<span class="addReword">the tribes of Reuben and Gad</span>’ instead of ‘the Reubenite and the Gadite’. (Josh 13:8) This is usually done to give better English fluency and understanding.</li>
    <li><b>Sample</b>: ‘<span class="unsure">in the clouds</span>’ <b>represents</b> a word or phrase where we really can’t determine what the original author was probably trying to say.
        Sometimes we lack cultural understanding, sometimes it’s a rarely used original language word, and sometimes the original phrase or sentence just doesn’t seem to make sense in the context.
        Note that this formatting can also be combined with some of the above formats like ‘<span class="RVadd unsure">thing</span>’.</li>
    <li><b>Sample</b>: ‘<span class="wj">Once there was a man with…</span>’ <b>is used for</b> anything that it seems that Yeshua/Jesus actually spoke.
        (There’s no speech marks in the original manuscripts, so some interpretation decisions are required.)
        Although the invention of <em>red-letter Bibles</em> was possibly a sales booster technique from <a href="https://en.wikipedia.org/wiki/Red_letter_edition">the late 1800’s</a>,
            it is popular with some readers (although we consider that it also might be a distraction from understanding the context of the direct speech, hence we use a <span class="wj">less prominent colour</span> than <span style="color:red">red</span>.)
        With modern display (and even printing) technologies, the <em>OET</em> team plan to also use colour to mark direct speech from other speakers in the future
            (although we also plan to make it possible for online readers to disable it).</li>
</ul>
<p class="note">More coming...</p>
<p class="note"><small><b>Note</b>: Most older English Bible translations use <i>italics</i> to indicate <b>added</b> words,
    even though most other English literature uses <i>italics</i> for <em>emphasis</em>
    (not for things like added words which should actually be ‘deemphasised’).</small></p>
<p class="note"><small><b>Note</b>: Most other English Bible translations don’t indicate the other kinds of changes to their readers,
        even though they’ve also had to make them.
    The <em>OET-RV</em> displays them because it’s intended for serious study,
        but we also plan to make ways to hide these details for easy and undistracted reading.</small></p>
<p class="note"><small>Technical readers might wish to view the <a href="https://OpenEnglishTranslation.Bible/Resources/Formats">encoding conventions</a>
        used to mark these various features in our <a href="https://GitHub.com/Freely-Given-org/ESFM">ESFM files</a>.</small></p>
<h1>Transliterations</h1>
<p class="note">The <em>OET</em> uses a unique set of characters for transliterating Hebrew and Greek characters, taking advantage of the modern Unicode character set which is now available to us.
    This has the disadvantage of being different from the transliterations commonly used in academia, but the advantage of being designed with the less technical reader in mind,
        i.e., we’ve tried to make it easier for the non-expert who’s familiar with the English alphabet to guess at the sound of the letter.
    We’ve also tried to take advantage of single Unicode characters like <b>æ</b> and <b>ʦ</b> to represent two English letters as a match for the single letters in the other languages.</p>
<p class="note">Long vowels are indicated with the macron over the vowel, i.e., ‘ā ē ī ō ū’ versus the normal ‘a e i o u’.</p>
<p class="note">More to come...</p>
<h1>Names of people and places</h1>
<p class="note">Imagine that your mother named you ‘Charlotte’ (pronounced <i><b>shar</b>-lot</i>) after your grandmother,
but when you moved to another country where they weren’t so familiar with the name,
people there read it and pronounced it as <i>char-<b>lot</b>-tee</i>.
You’d basically have two choices:</p>
<ol><li>Correct them and tell them that you are <i><b>shar</b>-lot</i> not <i>char-<b>lot</b>-tee</i>, or</li>
<li>Just put up with it and hope your mother never visits that place or she’d be horrified.</li></ol>
<p class="note">If you’d choose #1 above, imagine that your name was Yacobos but all English Bible readers called you James, which is totally and utterly different from your real name.
Would it bug you? If it would, hopefully you’ll appreciate the <em>OET</em> more than those people who’d have chosen #2.</p>
<p class="note">The <em>OET</em> can make us uncomfortable if we’re happy to continue to mispronounce people’s names.
If that’s you, please just continue to enjoy your old Bible.
But if you’d prefer to be more considerate to others, then make the effort to pronounce their names better,
even if it’s hard for us now to get those old, wrong names out of our minds.</p>
<h1>Other</h1>
<p class="note">Omitted verses are marked with the character ◘ (with a link to our <a href="{'../'*level}OET/missingVerses.htm">missing verses page</a>) to indicate that we didn’t accidentally miss translating it.
The reason why such verses are not included is usually because the original language text was missing in the oldest manuscripts and thus believed to be a later addition in later copies.</p>
<p class="note">More to come...</p>'''
    assert keyHTML.count( '<li>' ) == keyHTML.count( '</li>' )
    assert keyHTML.count( '<ol>' ) == keyHTML.count( '</ol>' )
    assert keyHTML.count( '<p' ) == keyHTML.count( '</p>' )
    assert keyHTML.count( '<span' ) == keyHTML.count( '</span>' )
    topHtml = makeTop(level, None, 'OETKey', None, state, metadata=(
        'Key to the Open English Translation',
        'Understand the names, symbols, formatting and translation conventions used in the Open English Translation.'))
    html = f'''{topHtml}
{keyHTML}
{makeBottom( level, None, 'OETKey' )}'''
    assert checkHtml( 'OETKey', html )

    filepath = buildFolder.joinpath( 'OETKey.htm' )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as htmlFile:
        htmlFile.write( html )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  {len(html):,} characters written to {filepath}" )
# end of createSitePages._createOETKeyPage


def _createMainIndexPage( level, folder:Path, state:State ) -> bool:
    """
    Creates and saves the main index page.
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"_createMainIndexPage( {level}, {folder}, {state.BibleVersions} )" )

    # Create the very top level index file
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 1:
        vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"Creating {'TEST ' if state.TEST_MODE_FLAG else ''}main index page for {len(state.BibleVersions)} versions…" )
    html = makeTop(level, None, 'TopIndex', None, state, metadata=(
        'Open Bible Data — Bible translations and study tools',
        'Read the Open English Translation, compare Bible versions, and study passages with interlinears, dictionaries and translation notes.'))
    if state.TEST_MODE_FLAG:
        html = html.replace( '<body class="container">', '<body class="container"><p class="note"><a href="../">UP TO MAIN NON-TEST SITE</a></p>')
    bodyHtml = f'<!--_createMainIndexPage--><h1 id="Top">{state.SITE_NAME} TEST Home</h1>' \
        if state.TEST_MODE_FLAG else f'<!--_createMainIndexPage--><h1 id="Top">{state.SITE_NAME} Home</h1>'
    html = f'''{html}
{bodyHtml}
<p class="note">Welcome to this <em>{state.SITE_NAME}</em> site created to share God’s fantastic message with everyone,
    and with a special interest in helping Bible translators around the world.</p>
<p class="note">Choose a <b>version abbreviation</b> above to view Bible ‘books’ <b>by section</b> (recommended) or <b>by document</b> (might be slow to load for large documents) or <b>by chapter</b> (often rather arbitrary divisions).</p>
<p class="note">The <a href="rel/"><b>Related</b> passage</a> option shows OET-RV sections with any parallel or related content (especially in the ‘Messiah accounts’: John, Mark, Matthew, and Luke), as well as listing out all of the cross-references. (Because it’s wide, it’s best viewed on a wide-screen or in landscape mode.)</p>
<p class="note">For individual ‘verses’ you can see the OET-RV with the OET-LV underneath it, plus many other different translations, plus some translation notes in the <a href="par/"><b>Parallel</b> verse</a> view (best viewed in portrait mode).</p>
<p class="note">The <a href="lst/"><b>Simple</b> verse list</a> view is similar to the <em>Parallel verse</em> view, except much more compact.</p>
<p class="note">The <a href="ilr/"><b>Interlinear</b> verse</a> view shows the OET-RV and OET-LV aligned with the original Hebrew or Greek words (including a ‘reverse interlinear’).</p>
<p class="note"><b><a href="tpc/">Topics</a></b> takes you to an index of several hundred interesting topics which each have a list of passages displayed for you to read through to come to your own conclusions.</p>
<p class="note"><b><a href="pln/">Plans</a></b> offers four 365-day Bible reading plans (traditional or chronological, with or without the deuterocanonical books) based on OET sections, and a page where you can choose a plan and see each day’s readings.</p>
<p class="note">The <b><a href="ref/">Reference</a></b> link makes both Hebrew and Greek word lists and also Strong’s numbers lists available for further study, as well as lists of Bible people, places, flora, and fauna, etc.</p>
<p class="note">The <b><a href="dct/">Dictionaries</a></b> link takes you to our adapted <em>Tyndale Bible Dictionary</em> and <em>UBS Hebrew and Greek dictionaries</em>.</p>
<p class="note">The <b><a href="Search.htm">Search</a></b> link allows you to find English words (from a range of versions), or even Greek/Hebrew words, within the Bible texts.</p>
<p class="note"><small>Last rebuilt: {date.today()} (with OET {state.OET_VERSION_NUMBER_STRING}) by {state.SITE_ABBREVIATION} {SHORT_PROGRAM_NAME} {state.OBD_PROGRAM_VERSION_NUMBER_STRING}</small></p>
{makeBottom( level, None, 'TopIndex' )}'''
    assert checkHtml( 'TopIndex', html )

    filepath = folder.joinpath( 'index.htm' )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as htmlFile:
        htmlFile.write( html )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  {len(html):,} characters written to {filepath}" )

#     # Create the versions index file (in case it's needed)
#     vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"Creating versions {'TEST ' if state.TEST_MODE_FLAG else ''}index page for {len(state.BibleVersions)} versions…" )
#     html = makeTop( level+1, None, 'TopIndex', None, state ) \
#             .replace( '__TITLE__', 'TEST {state.SITE_NAME} Versions' if state.TEST_MODE_FLAG else '{state.SITE_NAME} Versions') \
#             .replace( '__KEYWORDS__', 'Bible, translation, English, OET' )
#     if state.TEST_MODE_FLAG:
#         html = html.replace( '<body class="container">', '<body class="container"><p class="index"><a href="{'../'*level}">UP TO MAIN NON-TEST SITE</a></p>')
#     bodyHtml = """<!--createVersionsIndexPage--><h1 id="Top">{state.SITE_NAME} TEST Versions</h1>
# """ if state.TEST_MODE_FLAG else """<!--_createMainIndexPage--><h1 id="Top">{state.SITE_NAME} Versions</h1>
# """

#     bodyHtml = f'{bodyHtml}<p class="index">Select one of the above Bible version abbreviations for views of entire documents (‘<i>books</i>’) or sections or chapters, or else select either of the Parallel or Interlinear verse views.</p><!--index-->\n<ol>'
#     for versionAbbreviation in state.BibleVersions:
#         bodyHtml = f'{bodyHtml}<li><b>{versionAbbreviation}</b>: {state.BibleNames[versionAbbreviation]}</li>'
#     bodyHtml = f'{bodyHtml}</ol>'

#     html += bodyHtml + f'<p class="index"><small>Last rebuilt: {date.today()} (OET {state.OET_VERSION_NUMBER_STRING})</small></p>' + makeBottom( level, None, 'TopIndex' )
#     assert checkHtml( 'VersionIndex', html )

#     filepath = folder.joinpath( 'index.htm' )
        # assert not filepath.is_file() # Check that we're not overwriting anything
#     with open( filepath, 'wt', encoding='utf-8' ) as htmlFile:
#         htmlFile.write( html )
#     vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"  {len(html):,} characters written to {filepath}" )
# end of createSitePages._createMainIndexPage


def _getFolderSize( start_path='.' ) -> int:
    """
    Adapted from https://stackoverflow.com/questions/1392413/calculating-a-directorys-size-using-python
    """
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(start_path):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            # skip if it is symbolic link
            if not os.path.islink(fp):
                total_size += os.path.getsize(fp)
    return total_size
# end of createSitePages._getFolderSize


def briefDemo() -> None:
    """
    Main program to handle command line parameters and then run what they want.
    """
    BibleOrgSysGlobals.introduceProgram( __name__, PROGRAM_NAME_VERSION, LAST_MODIFIED_DATE )

    # Demo the createSitePages object
    _createSitePages()
# end of createSitePages.briefDemo

def fullDemo() -> None:
    """
    Full demo to check class is working
    """
    BibleOrgSysGlobals.introduceProgram( __name__, PROGRAM_NAME_VERSION, LAST_MODIFIED_DATE )

    # Demo the createSitePages object
    _createSitePages()
# end of createSitePages.fullDemo

if __name__ == '__main__':
    from multiprocessing import set_start_method, freeze_support
    set_start_method('fork') # The default was changed on POSIX systems from 'fork' to 'forkserver' in Python3.14
    freeze_support() # Multiprocessing support for frozen Windows executables

    # Configure basic Bible Organisational System (BOS) set-up
    parser = BibleOrgSysGlobals.setup( SHORT_PROGRAM_NAME, PROGRAM_VERSION, LAST_MODIFIED_DATE )
    BibleOrgSysGlobals.addStandardOptionsAndProcess( parser )
    # BibleOrgSysGlobals.maxProcesses = min(BibleOrgSysGlobals.maxProcesses, 20) # If we have memory or system overload problems

    fullDemo()

    BibleOrgSysGlobals.closedown( PROGRAM_NAME, PROGRAM_VERSION )
    print( f"\nThis build of the{' TEST' if state.TEST_MODE_FLAG else ''} site (which completed) was done using {'a single process' if BibleOrgSysGlobals.maxProcesses==1 else f'{BibleOrgSysGlobals.maxProcesses} processes'}\n"
           f"    with {'STRICT' if BibleOrgSysGlobals.strictCheckingFlag else 'NON-strict'} BibleOrgSys checking and with asserts {f'ENABLED' if __debug__ else 'DISABLED'}.\n"
           f"  Word pages and other reference pages {f'WERE NOT' if state.REUSE_EXISTING_WORD_PAGES_FLAG else 'WERE'} built." )
# end of createSitePages.py
