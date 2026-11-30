#!/usr/bin/env -S uv run
# -\*- coding: utf-8 -\*-
# SPDX-FileCopyrightText: © 2023 Robert Hunt <Freely.Given.org+OBD@gmail.com>
# SPDX-License-Identifier: CC0-1.0
#
# createSectionPages.py
#
# Module handling OpenBibleData createSectionPages functions
#
# Copyright (C) 2023-2026 Robert Hunt
# Author: Robert Hunt <Freely.Given.org+OBD@gmail.com>
# This source code is marked with CC0 1.0 Universal.
#    To view a copy of this license, visit http://creativecommons.org

"""
Module handling createSectionPages functions.

Assumes that all books are already loaded.

createOETSectionLists( rvBible:ESFMBible, state:State ) -> bool
createOETSectionPages( level:int, folder:Path, rvBible:ESFMBible, lvBible:ESFMBible, state:State ) -> list[str]
createSectionPages( level:int, folder:Path, thisBible, state:State ) -> list[str]
findSectionNumber( versionAbbreviation:str, refBBB:str, refC:str, refV:str, state:State ) -> int|None
briefDemo() -> None
fullDemo() -> None
main calls fullDemo()

CHANGELOG:
    2023-08-07 Handle additional ESFM section headings, etc.
    2023-08-18 Handle additional section headings separated by semicolons
    2023-12-24 Added findSectionNumber() and livenSectionReferences() functions
    2024-01-24 Use new BibleOrgSys getContextVerseDataRange() function for OET-LV verse range
    2024-01-27 Add 'related section' links for OET and OET-RV pages
    2024-03-10 Add chapter bars to section pages, and add navigation to bottom of the pages as well
    2024-06-14 Make section cross-ref clicks go to parallel passage pages
    2024-06-26 Added BibleMapper.com maps to OET sections
    2025-02-02 Added ID to clinksPar (at top of page only)
    2025-03-24 Liven Readers' Version and Literal Version headings
    2025-05-21 Remove superfluous section headings in Psalms on the five "book" boundaries (chapters 1,42,73,90,107)
    2025-09-21 Change character in nav row from ◘ (also used for missing verses) to ‴ for 'Related section view'
    2025-10-06 Add chappter bars to section index pages for books
    2025-11-17 Add OET-RV s2 headings to additional section headings list
    2026-01-07 Added OET Logo
    2026-04-22 Section indexes are now made BEFORE pickling
    2026-06-17 Added prev/next links on section index pages
    2026-06-29 Improved handling of ms1 fields in conjunction with new BibleOrgSys (Rust) code
    2026-07-06 Added OBI images to OET-RV
    2026-07-26 Added d and s4 lines to OET and OET-RV section heading index pages
    2026-08-22 Import convertVerseEntryListToHtml directly from openbibledata_rust (convert.py deleted)
    2026-08-22 livenSectionReferences() deleted -- dead code since the convert.py deletion
                (the Rust convertVerseEntryListToHtml now livens \r fields itself,
                using liven_section_references_core with a booksToLoad availability check)
    2026-08-24 Flatten \add exegesis markers (e.g., '#Rest Days' in the Psalm 92 title)
                to plain text in section names/lists -- that specialised formatting
                isn't relevant in the section lists displayed on the index pages
    2026-08-25 findSectionNumber() converted to Rust (openbibledata_rust.findSectionNumber,
                see Rust/src/section_numbers.rs) -- the Python function is now a thin wrapper
    2026-08-25 The OETHandlers functions are now imported from the Rust openbibledata_rust module (the Python OETHandlers.py was deleted).
    2026-09-03 Stop applying the Heb/Grk grammatical colourisation classes on section pages because their CSS doesn't style them -- the shared dark-mode rules were painting those words unreadably.
    2026-09-04 Disable the TEST_MODE 'noLinkYet' highlighting on OET-RV single-column section pages (which have no OET-LV alongside), via addNoLinkYetSpans=False.
    2026-09-05 Fixed non-OET (e.g., BSB/NET/T4T) section index pages: they used a stale sectionFilename
                (the last-written section file) and so every index link went to the final section.
                Extracted createNonOETSectionIndexParagraphs() which links each entry to its own file,
                and passed bySec/{indexFilename} to makeTop (was bySec/{sectionFilename}).
    2026-09-15 ESFM word-link livening is now fused (single-pass) into openbibledata_rust.convertVerseEntryListToHtml via its new livenWordLinks/colouriseWordClasses/addNoLinkYetSpans keyword args, so the old livenOETWordLinks/livenOETCompatibleBereanWordLinks calls have been removed. (Section lists now store un-livened entries; livening happens once, at the page-creation convert — the old code livened twice, at list-build and again (no-op) at page-build.)
    2026-09-24 Added extra warnings when OET-RV or OET-LV are shown alone
    2026-10-12 Map complete OET-RV passages to OET-LV with BOS before rendering side-by-side rows.
    2026-10-24 Use traditional book abbreviations on other versions' section pages and controls.
    2026-11-01 Honour the OET 66/all book preference in previous/next section-index links.
    2026-11-01 Select section chapters at the section start or an interior verse-one anchor.
    2026-11-01 Mark the selected book on section pages and per-book indexes.
    2026-11-01 Omit the Intro chapter-choice link when it targets the current section.
    2026-11-02 Open section-index entries at the top of their section pages.
    2026-11-03 Generate static chapter/verse navigation before writing each page.
    2026-11-05 Use full passage ranges and headings in individual section metadata.
    2026-11-05 Distinguish edition and book section indexes, including books without headings.
    2026-11-13 Add a ⇔ link to the 2-column OET view after the next arrow on OET-RV section pages.
    2026-11-23 Add RV and LV single-column links after the next arrow on OET side-by-side section pages.
    2026-11-27 Show any traditional book abbreviation in the section headings and navigation bars, e.g., '2 KEF (2 PET)'.
"""
from pathlib import Path
import os
import re
import logging
from collections import defaultdict

import BibleOrgSys.BibleOrgSysGlobals as BibleOrgSysGlobals
from BibleOrgSys.BibleOrgSysGlobals import fnPrint, vPrint, dPrint
from bible_organisational_system import getSmallLeadingInt
from BibleOrgSys.Formats.ESFMBible import ESFMBible, ESFM_WORD_NUMBER_REGEX
import bos_books_codes_py

from navigation import mapHtmlLinks, bookAbbreviation, oetBookNavigationLinks
from pageMetadata import metadataBookName, readingIndexMetadata, sectionMetadata
from settings import State
from oetPassages import renderOETLVPassage, oetLVSourceLink, oetSingleColumnLinks
from bibleNavigation import addReferenceNavigation
from html import do_OET_RV_HTMLcustomisations, do_OET_LV_HTMLcustomisations, do_LSV_HTMLcustomisations, do_T4T_HTMLcustomisations, \
                    makeTop, makeBottom, makeBookNavListParagraph, removeDuplicateCVids, checkHtml
from Bibles import getBibleMapperMaps, getOpenBibleImages
from openbibledata_rust import convertVerseEntryListToHtml, findSectionNumber as rustFindSectionNumber, getOETTidyBBB


LAST_MODIFIED_DATE = '2026-10-24' # by RJH
SHORT_PROGRAM_NAME = "createSectionPages"
PROGRAM_NAME = "OpenBibleData createSectionPages functions"
PROGRAM_VERSION = '0.96'
PROGRAM_NAME_VERSION = f'{SHORT_PROGRAM_NAME} v{PROGRAM_VERSION}'

DEBUGGING_THIS_MODULE = False

NEWLINE = '\n'

SECTION_REASON_NAME_DICT = { 'Headers':'Headers', 'is1':'Introduction section heading',
                            'iex':'Chapter introduction','c/iex':'Chapter introduction',
                         'c':'Start of chapter', 's1':'Section heading', 'c/s1':'Section heading', 's1/c':'Section heading',
                         'ms1':'Main section', 'c/ms1':'Main section', 'ms1/c':'Main section',
                         'ms1/s1':'Main section with section heading', 'ms1/c/s1':'Main section with section heading' }
SECTION_HEADING_NAME_DICT = { 'r':'section cross-reference', 'd':'song/Psalm details',
                            's1':'section heading', 's2':'sub-heading', 's3':'sub-heading3', 's4':'sub-heading4',
                            'alt_r':'Alternate section cross-reference', 'alt_d':'Alternate song/Psalm details',
                            'alt_s1':'Alternate section heading', 'alt_s2':'Alternate sub-heading', 'alt_s3':'Alternate 3rd level section heading', 'alt_s4':'Alternate 4th level section heading', }

def removeAddSpanFormatting( headingTextHtml:str ) -> str:
    """
    Convert leftover \\add segments (e.g., from '\\d An accompanied song for \\add #Rest Days\\add*.')
        into plain text by removing the <span class="add">…</span> wrapper
        and any specialised exegesis prefix character (like # for 'changed number').
        (That specialised formatting isn't relevant in the section lists displayed on the index pages.)
    """
    cleanedTextHtml = re.sub( r'<span class="add">\??[-+=≡&@*#%^!≈>]?(.*?)</span>', r'\1', headingTextHtml )
    assert '<span class="add' not in cleanedTextHtml, f"Unhandled add segment: {headingTextHtml=} -> {cleanedTextHtml=}"
    return cleanedTextHtml
# end of createSectionPages.removeAddSpanFormatting


XREF_REGEX = re.compile( r'\\x .+?\\x\*' )
FOOTNOTE_REGEX = re.compile( r'\\f .+?\\f\*' )

def createOETSectionLists( rvBible:ESFMBible, state:State ) -> bool:
    """
    Make our list of section headings
       The BibleOrgSys section index already contains a list of sections

    Here is the expected section index data for OET-RV Daniel:
        0/ -1:0 SectionEntry(ends -1:12 lines 0-12 Headers "DAN" [])
        1/ -1:14 SectionEntry(ends -1:30 lines 14-30 is1 "Introduction" [])
        2/ 1:0 SectionEntry(ends 0:0 lines 32-0 ms1/c "The account about Daniel and his friends" [chapters, c])
        3/ 1:1 SectionEntry(ends 1:21 lines 36-117 s1/c "Daniel and his friends in Babylon" [chapters, c])
        4/ 2:1 SectionEntry(ends 2:23 lines 118-210 s1/c "Nevukadnetstsar's dream" [chapters, c])
        5/ 2:24 SectionEntry(ends 2:45 lines 211-292 s1 "Daniel explains the king's dream" [chapters, c])
        6/ 2:46 SectionEntry(ends 2:49 lines 293-311 s1 "Daniel is rewarded by the king" [chapters, c])
        7/ 3:1 SectionEntry(ends 3:7 lines 312-340 s1/c "The command to worship the statue" [chapters, c])
        8/ 3:8 SectionEntry(ends 3:18 lines 341-383 s1 "Daniel's three friends get tattled on" [chapters, c])
        9/ 3:19 SectionEntry(ends 3:30 lines 384-440 s1 "Shadrak, Meyshak, and Avednego thrown into the fire" [chapters, c])
        10/ 4:1 SectionEntry(ends 4:18 lines 441-526 s1/c "Nevukadnetstsar's second dream" [chapters, c])
        11/ 4:19 SectionEntry(ends 4:33 lines 527-589 s1 "The saving/explaining of Daniel of dream of King" [chapters, c])
        12/ 4:34 SectionEntry(ends 4:37 lines 590-610 s1 "Nevukadnetstsar praises God" [chapters, c])
        13/ 5:1 SectionEntry(ends 5:31 lines 611-741 s1/c "The writing on the wall" [chapters, c])
        14/ 6:1 SectionEntry(ends 6:28 lines 742-863 s1/c "Daniel gets fed to the lions" [chapters, c])
        15/ 7:0 SectionEntry(ends 0:0 lines 864-0 ms1/c "Daniel's visions" [chapters, c])
        16/ 7:1 SectionEntry(ends 7:14 lines 867-937 s1/c "Daniel's vision of four creatures" [chapters, c])
        17/ 7:15 SectionEntry(ends 7:28 lines 938-997 s1 "The meaning of the visions" [chapters, c])
        18/ 8:1 SectionEntry(ends 8:14 lines 998-1055 s1/c "Daniel's sheep and goat vision" [chapters, c])
        19/ 8:15 SectionEntry(ends 8:27 lines 1056-1109 s1 "Gavri'el explains Daniel's vision" [chapters, c])
        20/ 9:1 SectionEntry(ends 9:19 lines 1110-1180 s1/c "Daniel prays for his people" [chapters, c])
        21/ 9:20 SectionEntry(ends 9:27 lines 1181-1213 s1 "Gavri'el explains God's revelation" [chapters, c])
        22/ 10:1 SectionEntry(ends 11:1 lines 1214-1309 s1/c "God's terrifying revelation to Daniel" [chapters, c])
        23/ 11:2 SectionEntry(ends 11:20 lines 1310-1383 s1 "The kings of Egypt and Syria" [chapters, c])
        24/ 11:21 SectionEntry(ends 11:45 lines 1384-1475 s1 "The evil Syrian king" [chapters, c])
        25/ 12:1 SectionEntry(ends 12:13 lines 1476-1538 s1/c "The ending of time" [chapters, c])
    """
    state.sectionsListsForHeaders, state.sectionsListsForSections = {}, {}
    state.sectionsListsForHeaders['OET-RV'], state.sectionsListsForSections['OET-RV'] = {}, {}
    for BBB in state.BBBsToProcess['OET']:
        # Firstly, make a list of additional section headings (\\rem /s1 fields in OET-RV)
        additionalSectionHeadingsDict = defaultdict( list )
        rvVerseEntryList, _rvContextList = rvBible.getContextVerseData( (BBB,) )
        C = V = '0'
        for n, entry in enumerate( rvVerseEntryList ):
            # if n < 7: print( f"OET-RV {BBB} section index {n}: {entry}" )
            marker = entry.getMarker()
            if marker not in ('c','v', 's2','s3','s4', 'd', 'rem'): continue
            rest = entry.getOriginalText()
            if marker == 'c': C, V = rest, '0'
            elif marker == 'v': V = rest
            elif marker in ('s2','s3','s4'):
                plusOneV = str( getSmallLeadingInt(V) + 1 ) # Also handles verse ranges
                additionalSectionHeadingsDict[(C,plusOneV)].append( (marker,rest) )
            elif marker == 'd':
                plusOneV = str( getSmallLeadingInt(V) ) # Also handles verse ranges
                # We'll handle the formatting here in advance --
                #    delete word numbers, xrefs, & footnotes, and handle add markers
                rest = ESFM_WORD_NUMBER_REGEX.sub( '', rest )
                rest = XREF_REGEX.sub( '', rest )
                rest = FOOTNOTE_REGEX.sub( '', rest ) \
                    .replace( '\\add ', '<span class="add">' ).replace( '\\add*', '</span>' )
                rest = removeAddSpanFormatting( rest ) # e.g., '\add #Rest Days\add*' --> 'Rest Days'
                additionalSectionHeadingsDict[(C,plusOneV)].append( (marker,rest) )
            elif marker == 'rem':
                if not rest.startswith( '/' ): continue
                given_marker = rest[1:].split( ' ', 1 )[0]
                assert given_marker in ('s1','r','s2','s3', 'd'), f"OET-RV {BBB} {C}:{V} {given_marker=}"
                rest = rest[len(given_marker)+2:] # Drop the '/marker ' from the displayed portion
                plusOneV = str( getSmallLeadingInt(V) + 1 ) # Also handles verse ranges
                for sectionChunk in rest.split( '; ' ):
                    additionalSectionHeadingsDict[(C,plusOneV)].append( (f'alt_{given_marker}',sectionChunk) )
        # if additionalSectionHeadingsDict \
        # and BBB in ('GEN','EXO','LEV','NUM','DEU', 'SA2', 'CH1','CH2', 'JOB','PRO', 'ISA','JER', 'EZE','AMO','DAN'):
        #     print( f"\nHERE1 with s2 {BBB} {additionalSectionHeadingsDict}" )

        if not rvBible[BBB]._SectionIndex: # no sections in this book, e.g., FRT
            continue
        # # RUST IMPLEMENTATION TEST
        # if BBB in ('HAG','MRK'):
        #     if 0: # writing
        #         with open( f'OET-RV_{BBB}_sections.txt', 'wt', encoding='utf-8') as test_file:
        #             test_file.write( f"OET-RV {BBB} {len(rvBible[BBB]._SectionIndex)}\n" )
        #             for n,(startCV, sectionIndexEntry) in enumerate( rvBible[BBB]._SectionIndex.items() ):
        #                 test_file.write( f"{n} {startCV=} {sectionIndexEntry=}\n" )
        #     else: # Reading and checking
        #         for ii, internalBibleEntry in enumerate( rvBible[BBB] ):
        #             print( f"OET-RV {BBB} {ii} {internalBibleEntry.marker=} {internalBibleEntry.cleanText=}")
        #         for n,(startCV, sectionIndexEntry) in enumerate( rvBible[BBB]._SectionIndex.items() ):
        #             print( f"  {n} {BBB} {startCV=} {sectionIndexEntry=}" )
        #         with open( f'OET-RV_{BBB}_sections.txt', 'rt', encoding='utf-8') as test_file:
        #             fileChunks = test_file.read().split( '\n' )
        #         expectedCntStr = f"OET-RV {BBB} {len(rvBible[BBB]._SectionIndex)}"
        #         assert expectedCntStr == fileChunks[0], f"{expectedCntStr=} {fileChunks[0]=}"
        #         for n,(startCV, sectionIndexEntry) in enumerate( rvBible[BBB]._SectionIndex.items() ):
        #             currentEntry = f"{n} {startCV=} {sectionIndexEntry=}"
        #             assert currentEntry == fileChunks[n+1], f"Section index mismatch for OET-RV {BBB} {n} {startCV=}\n   {currentEntry=}\n{fileChunks[n+1]=}"

        # Now create the main sections lists for this book
        bkObject = rvBible[BBB]
        # The headers include ms1, s2, and alternate headings, the sections only includes the s1
        state.sectionsListsForHeaders['OET-RV'][BBB], state.sectionsListsForSections['OET-RV'][BBB] = [], []
        offset = 0
        hadMS1 = None
        for n,(startCV, sectionIndexEntry) in enumerate( bkObject._SectionIndex.items() ):
            startC,startV = startCV
            # if BBB=='PSA' and additionalSectionHeadingsDict: print( f"\nTop of {BBB} loop {startCV=} {startC}:{startV}" )
            endC,endV = sectionIndexEntry.getEndCV()
            # if additionalSectionHeadingsDict: print( f"End {endC}:{endV}" )
            sectionName, reasonMarker = sectionIndexEntry.getSectionNameReason()
            if '<span class="add"' in sectionName: # e.g., from \d psalm titles -- flatten to plain text for our section lists
                sectionName = removeAddSpanFormatting( sectionName )
            # print( f'''OET {BBB} Section {n} processing: {startC}:{startV}-{endC}:{endV} {f'{len(hadMS1)=}' if isinstance(hadMS1, InternalBibleEntryList) else f'{hadMS1=}'} {reasonMarker=} {sectionName=}''' )

            # Header list has ms1 separately
            if 'ms1' in reasonMarker:
                # print( f"  OET {BBB} Section {n} has ms1: {startC}:{startV}-{endC}:{endV} {reasonMarker=} {sectionName=}" )
                assert hadMS1 is None, f"    OET {BBB} Section {n} didn't expect 2nd ms1: {startC}:{startV}-{endC}:{endV} {reasonMarker=} {sectionName=} {len(state.sectionsListsForHeaders['OET-RV'][BBB])=} {len(state.sectionsListsForSections['OET-RV'][BBB])=}"
                hadMS1 = True

            # Find any additional headings, e.g., /rem \s1 fields which are later displayed in the section index to help readers find the section that they're looking for
            if additionalSectionHeadingsDict:
                # if BBB=='PSA': print( f"{startCV=} {startC}:{startV} {sectionIndexEntry=}" )
                intStartC, intStartV = int(startC), getSmallLeadingInt(startV)
                # if BBB=='PSA': dPrint( 'Normal', DEBUGGING_THIS_MODULE, f"OET {NEWLINE*2}createOETSectionLists {n}: {BBB}_{startC}:{startV} {type(sectionIndexEntry)} {sectionIndexEntry=}" )
                # Insert any additional section headings BEFORE this one
                thisAltHeadings = []
                for (addC,addV),additionalFieldList in additionalSectionHeadingsDict.copy().items():
                    # print( f"{addC}:{addV} {additionalFieldList=}" )
                    if int(addC) < intStartC \
                    or addC==startC and int(addV) < intStartV and addV!='0':
                        for additionalMarker,additionalFieldText in additionalFieldList:
                            if additionalMarker in ('alt_s1','alt_s2','alt_s3','alt_s4'):
                                additionalMarkerTextName = SECTION_HEADING_NAME_DICT[additionalMarker]
                                if additionalFieldText in thisAltHeadings:
                                    logging.critical( f"Have duplicate '{additionalFieldText}' alternative heading in OET-RV {BBB} {addC}:{addV}" )
                                else:
                                    for previousAltHeading in thisAltHeadings:
                                        if previousAltHeading.lower() in additionalFieldText.lower() or additionalFieldText.lower() in previousAltHeading.lower():
                                            logging.error( f"Have contained '{additionalFieldText}' vs '{previousAltHeading}' alternative headings in OET-RV {BBB} {addC}:{addV}" )
                                if sectionName.lower() in additionalFieldText.lower() or additionalFieldText.lower() in sectionName.lower():
                                    logging.warning( f"Have contained '{additionalFieldText}' vs '{sectionName}' alternative headings in OET-RV {BBB} {addC}:{addV}" )
                                state.sectionsListsForHeaders['OET-RV'][BBB].append( (addC,addV,additionalFieldText,additionalMarkerTextName,sectionFilename) )
                                thisAltHeadings.append( additionalFieldText )
                            elif additionalMarker in ('s2','s3','s4', 'd'):
                                additionalMarkerTextName = SECTION_HEADING_NAME_DICT[additionalMarker]
                                state.sectionsListsForHeaders['OET-RV'][BBB].append( (addC,addV,additionalFieldText,additionalMarkerTextName,sectionFilename) )
                            else:
                                logging.critical( f"createOETSectionPages ignored additional \\{additionalMarker} at OET-RV {BBB} {addC}:{addV}" )
                        del additionalSectionHeadingsDict[(addC,addV)]

            sectionName = sectionName.replace( "'", "’" ) # Replace apostrophes
            sectionFilename = f'{BBB}_S{n-offset}.htm'
            rvVerseEntryList, rvContextList = bkObject._SectionIndex.getSectionEntriesWithContext( startCV )
            if hadMS1 is True:
                assert len(rvVerseEntryList) > 0
                hadMS1 = rvVerseEntryList # Save these for the next loop
            elif hadMS1:
                rvVerseEntryList = hadMS1 + rvVerseEntryList # Prepend ms1 lines to these ones
                hadMS1 = None
            # Check that we don't have any duplicated verses in the section
            lastV = lastMarker = None
            for entry in rvVerseEntryList:
                marker, text = entry.getMarker(), entry.getOriginalText()
                if BibleOrgSysGlobals.verbosityLevel >= 3: dPrint( 'Info', DEBUGGING_THIS_MODULE, f"createOETSectionLists {marker=} {text=} {lastMarker=}" )
                if marker == 'v':
                    assert text != lastV, f"OET-RV {BBB} {startCV=} {text=} {lastV=}"
                    lastV = text
                elif marker=='mr' and lastMarker=='ms1': # We'll append the section reference to the sectionName for convenience
                    # print( f"Have {marker} after {lastMarker} with {reasonMarker=} {sectionName=} {text=}" )
                    sectionName = f'{sectionName} {text}' # Append the mr text to the ms1 title for later display in the index
                lastMarker = marker
            if hadMS1 is None:
                state.sectionsListsForSections['OET-RV'][BBB].append( (n-offset,startC,startV,endC,endV,sectionName,reasonMarker,rvContextList,rvVerseEntryList,sectionFilename) )
            else:
                offset += 1
            state.sectionsListsForHeaders['OET-RV'][BBB].append( (startC,startV,sectionName,reasonMarker,sectionFilename) )
            # if BBB=='PSA': print( f"  End of {BBB} loop: ({len(state.sectionsListsForHeaders['OET-RV'][BBB])}) {state.sectionsListsForHeaders['OET-RV'][BBB]=}")
        assert len(state.sectionsListsForHeaders['OET-RV'][BBB]) >= len(state.sectionsListsForSections['OET-RV'][BBB])

        if additionalSectionHeadingsDict: # Handle left-over additions
            if BibleOrgSysGlobals.verbosityLevel >= 2: dPrint( 'Normal', DEBUGGING_THIS_MODULE, f"OET-RV {BBB} didn't originally use {additionalSectionHeadingsDict=}")
            for (addC,addV),additionalFieldList in additionalSectionHeadingsDict.copy().items():
                # print( f"{c}:{v} {additionalFieldList}" )
                for additionalMarker,additionalFieldText in additionalFieldList:
                    additionalMarkerTextName = SECTION_HEADING_NAME_DICT[additionalMarker]
                    state.sectionsListsForHeaders['OET-RV'][BBB].append( (addC,addV,additionalFieldText,additionalMarkerTextName,sectionFilename) )
                del additionalSectionHeadingsDict[(addC,addV)]
            if additionalSectionHeadingsDict:
                if BibleOrgSysGlobals.verbosityLevel >= 2: dPrint( 'Normal', DEBUGGING_THIS_MODULE, f"{BBB} didn't use {additionalSectionHeadingsDict=}")
                assert False, "We want to stop here"
        assert len(state.sectionsListsForHeaders['OET-RV'][BBB]) >= len(bkObject._SectionIndex), f"{BBB}: {len(state.sectionsListsForHeaders['OET-RV'][BBB])=} {len(bkObject._SectionIndex)=}"

        # if BBB in ('GEN','EXO','LEV','NUM','DEU', 'SA2', 'CH1','CH2', 'JOB','PSA','PRO', 'ISA','JER', 'EZE','AMO','DAN'):
        #     print( f"\nHERE9 with d or s2 in {BBB}: ({len(state.sectionsListsForHeaders['OET-RV'][BBB])}) {state.sectionsListsForHeaders['OET-RV'][BBB]=} " )

        # if hadMS1:
        #     halt
        #     print( f"OET {BBB} original sections ({len(bkObject._SectionIndex)}):" )
        #     for n,(startCV, sectionIndexEntry) in enumerate( bkObject._SectionIndex.items() ):
        #         startC,startV = startCV
        #         # if additionalSectionHeadingsDict: print( f"{startCV=} {startC}:{startV}" )
        #         endC,endV = sectionIndexEntry.getEndCV()
        #         sectionName, reasonMarker = sectionIndexEntry.getSectionNameReason()
        #         print( f"  {n}: {startC}:{startV}-{endC}:{endV} {reasonMarker=} {sectionName=}" )
        #     print( f"OET {BBB} processed (including alternate) sections ({len(state.sectionsListsForSections['OET-RV'][BBB])}):" )
        #     for n,startC,startV,endC,endV,sectionName,reasonName,rvContextList,rvVerseEntryList,sectionFilename in state.sectionsListsForSections['OET-RV'][BBB]:
        #         print( f"  {n}: {startC}:{startV}-{endC}:{endV} {reasonName=} {sectionName=}" )

    return True
# end of createSectionPages.createOETSectionLists

def createOETSectionPages( level:int, folder:Path, rvBible:ESFMBible, lvBible:ESFMBible, state:State ) -> list[str]:
    """
    The OET is a pseudo-version which includes the OET-RV and OET-LV side-by-side.
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"createOETSectionPages( {level}, {folder}, {rvBible.abbreviation}, {lvBible.abbreviation} )" )
    assert rvBible.discoveryResults['ALL']['haveSectionHeadings']
    assert not lvBible.discoveryResults['ALL']['haveSectionHeadings']

    try: os.makedirs( folder )
    except FileExistsError: pass # they were already there

    # rvBooks = rvBible.books.keys() if 'ALL' in state.booksToLoad[rvBible.abbreviation] else state.booksToLoad[rvBible.abbreviation]
    # lvBooks = lvBible.books.keys() if 'ALL' in state.booksToLoad[lvBible.abbreviation] else state.booksToLoad[lvBible.abbreviation]
    # BBBsToProcess = reorderBooksForOETVersions( [rvKey for rvKey in rvBooks if rvKey in lvBooks] )
    navBookListParagraph = makeBookNavListParagraph( state.BBBLinks['OET'], 'OET', state )

    availableBBBs = []
    for BBB in state.BBBsToProcess['OET']:
        availableBBBs.append( BBB )

    # Now, make the actual section pages
    state.sectionsWithMaps = defaultdict( list )
    for BBB in state.BBBsToProcess['OET']:
        NT = bos_books_codes_py.is_new_testament_nr( BBB )
        ourTidyBBB = getOETTidyBBB( BBB )
        ourTidyBBBwithNotes = getOETTidyBBB( BBB, addNotes=True )
        # dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"OET {BBB=} {state.BBBsToProcess['OET']}/{len(state.BBBsToProcess['OET'])}")

        if rvBible.abbreviation in state.booksToLoad \
        and 'ALL' not in state.booksToLoad[rvBible.abbreviation] \
        and BBB not in state.booksToLoad[rvBible.abbreviation]:
            logging.critical( f"B Skipped OET sections not-included book: OET-RV {BBB}")
            continue # Only create pages for the requested RV books

        # This code used to prevent building of OET-RV DC books as there's no OET-LV version -- removed 2026-09-02
        # if lvBible.abbreviation in state.booksToLoad \
        # and 'ALL' not in state.booksToLoad[lvBible.abbreviation] \
        # and BBB not in state.booksToLoad[lvBible.abbreviation]:
        #     logging.critical( f"C Skipped OET sections not-included book: OET-LV {BBB}")
        #     continue # Only create pages for the requested LV books

        if BibleOrgSysGlobals.verbosityLevel >= 4: dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"{rvBible.abbreviation} {type(rvBible[BBB]._SectionIndex)=} {rvBible[BBB]._SectionIndex=}" )
        if not rvBible[BBB]._SectionIndex: # no sections in this book, e.g., FRT
            continue

        selectedBookNavListParagraph = makeBookNavListParagraph(state.BBBLinks['OET'], 'OET', state, currentBBB=BBB)
        numChapters = rvBible.getNumChapters( BBB )
        # chapterLinks = [f'<a title="Choose “book”" href="./">{ourTidyBBBwithNotes}</a>']
        # if numChapters >= 1:
        #     if rvBible.discoveryResults[BBB]['haveIntroductoryText']:
        #         chapterLinks.append( f'<a title="View document introduction instead" href="../byC/{BBB}_Intro.htm#Top">Intro</a>' )
        #     for c in range( 1, numChapters+1 ):
        #         chapterLinks.append( f'<a title="View chapter page instead" href="../byC/{BBB}_C{c}.htm#Top">{'Sg' if BBB=='PSA' else 'C'}{c}</a>' )
        # else:
        #     c = '0' # TODO: for now
        #     assert False, "We want to stop here"
        # chapterLinksParagraph = f'<p class="chLst">{" ".join( chapterLinks )}</p><!--chLst-->'

        sectionChapterLinks = [f'<a title="Choose “book”" href="./">{ourTidyBBBwithNotes}</a>']
        if numChapters >= 1:
            if rvBible.discoveryResults[BBB]['haveIntroductoryText']:
                sectionChapterLinks.append( f'<a title="View document introduction" href="{BBB}_S1.htm#Top">Intro</a>' )
            for c in range( 1, numChapters+1 ):
                C = str( c )
                target = sectionChapterTarget('OET-RV', BBB, C, state)
                sectionChapterLinks.append( f'<a title="Select section by chapter number" href="{target}">{'Sg' if BBB=='PSA' else 'C'}{C}</a>' )
        else:
            c = '0' # TODO: for now
            # assert False, f"We want to stop here because OET-RV {BBB} has {numChapters} chapters" # FRT
        sectionChapterLinksParagraph = f'<p class="chLst">{" ".join( sectionChapterLinks )}</p><!--chLst-->'


        # # First, get our list of sections
        numBBBSections = len(state.sectionsListsForSections['OET-RV'][BBB])
        # bkObject = rvBible[BBB]
        # state.sectionsListsForSections['OET-RV'][BBB] = []
        # for n,(startCV, sectionIndexEntry) in enumerate( bkObject._SectionIndex.items() ):
        #     # dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"OET {NEWLINE*2}createOETSectionPages {n}: {BBB}_{startC}:{startV} {type(sectionIndexEntry)} ({len(sectionIndexEntry)}) {sectionIndexEntry=}" )
        #     sectionName, reasonMarker = sectionIndexEntry.getSectionNameReason()
        #     dPrint( 'Verbose', DEBUGGING_THIS_MODULE,  f"{sectionName=} {reasonMarker=}" )
        #     reasonName = REASON_NAME_DICT[reasonMarker]
        #     startC,startV = startCV
        #     endC,endV = sectionIndexEntry.getEndCV()
        #     rvVerseEntryList, rvContextList = bkObject._SectionIndex.getSectionEntriesWithContext( startCV )
        #     sectionFilename = f'{BBB}_S{n}.htm'
        #     state.sectionsListsForSections['OET-RV'][BBB].append( (startC,startV,endC,endV,sectionName,reasonName,rvContextList,rvVerseEntryList,sectionFilename) )

        # Now, make the actual section pages
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 3:
            vPrint( 'Info', DEBUGGING_THIS_MODULE, f"    Creating section pages for OET {BBB}…" )
        # numExtrasSkipped = 0
        documentLink = f'<a title="Whole document view" href="../byDoc/{BBB}.htm#Top">{ourTidyBBBwithNotes}</a>'
        sectionIndexLink = f'<a title="Go up to OET section index" href="{BBB}.htm#Top">⌂</a> '
        detailsLink = f''' <a title="Show details about this work" href="{'../'*(level-1)}details.htm#Top">©</a>'''
        # just_had_MS1 = None
        lvChapterCache = {}
        for n,startC,startV,endC,endV,sectionName,reasonMarker,rvContextList,rvVerseEntryList,sectionFilename in state.sectionsListsForSections['OET-RV'][BBB]:
            # if endC == '?': # Then these are the additional/alternative headings
            #     unexpected # Should be gone now
            #     assert endV == '?'
            #     # numExtrasSkipped += 1
            #     continue
            # if 'ms1' in reasonMarker:
            #     gone_now # Only in sectionsListsForHeaders now
            #     # print( f"MS1 {n},{startC}:{startV}-{endC}:{endV},{sectionName},{reasonMarker},{rvContextList},{rvVerseEntryList}" )
            #     assert startV=='0' and endC=='0' and endV=='0'
            #     assert len(rvVerseEntryList) <= 4 # e.g., c, v=, ms1, mr
            #     just_had_MS1 = rvVerseEntryList
            #     continue # We don't want a separate page for this mostly empty dummy section
            # elif just_had_MS1 is not None:
            #     # print( f"Just had MS1 {n},{startC}:{startV}-{endC}:{endV},{sectionName},{reasonMarker},{rvContextList},{rvVerseEntryList}" )
            #     rvVerseEntryList = just_had_MS1 + rvVerseEntryList # Prepend the ms1 entries to these ones
            #     just_had_MS1 = None
            startChapterLink = f'''<a title="Chapter view" href="../byC/{BBB}_{'Intro' if startC=='-1' else f'C{startC}'}.htm#Top">{'Intro' if startC=='-1' else startC}</a>'''
            endChapterLink = f'''<a title="Chapter view" href="../byC/{BBB}_{'Intro' if endC=='-1' else f'C{endC}'}.htm#Top">{'Intro' if endC=='-1' else endC}</a>'''
            leftLink = f'<a title="Previous section" href="{BBB}_S{n-1}.htm#Top">←</a> ' if n>0 else ''
            rightLink = f' <a title="Next section" href="{BBB}_S{n+1}.htm#Top">→</a>' if n<numBBBSections-1 else ''
            relatedLink = f''' <a title="Related section view" href="{'../'*level}rel/{BBB}/{sectionFilename}#Top">‴</a>'''
            parallelLink = f''' <a title="Parallel verse view" href="{'../'*level}par/{BBB}/C{'1' if startC=='-1' else startC}V{startV}.htm#Top">║</a>'''
            interlinearLink = f''' <a title="Interlinear verse view" href="{'../'*level}ilr/{BBB}/C{'1' if startC=='-1' else startC}V{startV}.htm#Top">═</a>''' if BBB in state.booksToLoad['OET'] else ''
            oldLVLink = f"{'../'*level}OET-LV/byC/{BBB}_C{startC}.htm#V{startV}" # Replaced after rendering
            singleColumnLinks = oetSingleColumnLinks( f"{'../'*level}OET-RV/bySec/{BBB}_S{n}.htm#Top", oldLVLink )
            secNav = f'<p class="secNav">{sectionIndexLink}{leftLink}{documentLink} {startChapterLink}:{startV}–{endChapterLink}:{endV}{rightLink}{singleColumnLinks}{relatedLink}{parallelLink}{interlinearLink}{detailsLink}</p>'

            sectionHtml = f'''<h1 id="Top"><span title="Open English Translation">OET</span> by section {ourTidyBBBwithNotes.replace('YHN','YOHAN')} {'Intro' if startC=='-1' else startC}:{startV}</h1>
{secNav}
<h1>{'TEST ' if state.TEST_MODE_FLAG else ''}{sectionName}</h1>
{state.OET_UNFINISHED_WARNING_HTML_PARAGRAPH}
<div class="RVLVcontainer">
<h2><a title="View just the Readers’ Version by itself" href="{'../'*level}OET-RV/bySec/{BBB}_S{n}.htm#Top">Readers’ Version</a></h2>
<h2><a title="View just the Literal Version by itself" href="{'../'*level}OET-LV/byC/{BBB}_C{startC}.htm#V{startV}">Literal Version</a> <button type="button" id="marksButton" title="Hide/Show underline and strike-throughs" onclick="hide_show_marks()">Hide marks</button></h2>'''
            rvHtml = convertVerseEntryListToHtml( level, rvBible.abbreviation, (BBB,startC, startV), 'section', rvContextList, rvVerseEntryList, basicOnly=False, state=state, livenWordLinks=isinstance( rvBible, ESFMBible ), colouriseWordClasses=False )
            rvHtml = do_OET_RV_HTMLcustomisations( f'SectionA={BBB}_{startC}', rvHtml )
            # rvHtml = livenIORs( BBB, rvHtml, sections )

            lvHtml, firstNative = renderOETLVPassage(
                level, lvBible, (BBB,startC,startV), rvVerseEntryList, 'section', state, lvChapterCache )
            newLVLink = oetLVSourceLink(level, BBB, firstNative)
            sectionHtml = sectionHtml.replace( oldLVLink, newLVLink )
            secNav = secNav.replace( oldLVLink, newLVLink ) # For the bottom navigation bar
            # Handle footnotes so the same fn1 doesn't occur for both chunks if they both have footnotes
            rvHtml = rvHtml.replace( 'id="footnotes', 'id="footnotesRV' ).replace( 'id="crossRefs', 'id="crossRefsRV' ).replace( 'id="fn', 'id="fnRV' ).replace( 'href="#fn', 'href="#fnRV' )
            lvHtml = lvHtml.replace( 'id="footnotes', 'id="footnotesLV' ).replace( 'id="crossRefs', 'id="crossRefsLV' ).replace( 'id="fn', 'id="fnLV' ).replace( 'href="#fn', 'href="#fnLV' )
            combinedHtml = f'''<div class="chunkRV">{rvHtml}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img src="{'../'*level}OET-LogoMark-RGB-FullColor.png" alt="OET logo mark" height="15" style="float:right; margin-left:10px;"></a></div><!--chunkRV-->
<div class="chunkLV">{lvHtml}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img src="{'../'*level}OET-LogoMark-RGB-FullColor.png" alt="OET logo mark" height="15" style="float:right; margin-left:10px;"></a></div><!--chunkLV-->
'''
            combinedHtml = f'{removeDuplicateCVids( combinedHtml )}</div><!--RVLVcontainer-->'

            # Handle BibleMapper maps and notes -- could be zero or more for any one section
            bmmHtml = getBibleMapperMaps( level, BBB, startC, startV, endC, endV, state.preloadedBibles['OET-RV'], state )
            if bmmHtml:
                # print( f"{BBB} {startC}:{startV} to {endC}:{endV} got {len(bmmHtml)} map(s)")
                bmmHtml = f'''<div id="BMM" class="parallelBMM"><a title="Go to BMM copyright page" href="{'../'*level}BMM/details.htm#Top">BMM</a> <b><a href="https://BibleMapper.com" target="_blank" rel="noopener noreferrer">BibleMapper.com</a> Maps</b>: {bmmHtml}</div><!--end of BMM-->'''
                combinedHtml = f'{combinedHtml}\n<hr style="width:45%;margin-left:0;margin-top: 0.3em">\n{bmmHtml}'
                state.sectionsWithMaps[BBB].append( n )

            filepath = folder.joinpath( sectionFilename )
            pageChapterLinksParagraph = sectionChapterLinksParagraph.replace(
                f' <a title="View document introduction" href="{sectionFilename}#Top">Intro</a>', '' )
            top = makeTop(level, 'OET', 'section', f'bySec/{BBB}.htm#C{startC}V{startV}', state,
                    metadata=sectionMetadata('OET', BBB, startC, startV, endC, endV, sectionName, paired=firstNative is not None)) \
                    .replace( f'''<a title="{state.BibleNames['OET']}" href="{'../'*level}OET/bySec/{sectionFilename}#Top">OET</a>''',
                            f'''<a title="Up to {state.BibleNames['OET']}" href="{'../'*level}OET/">↑OET</a>''' )
            sectionHtml = f'''{top}<!--section page-->
{selectedBookNavListParagraph}
{pageChapterLinksParagraph.replace( 'class="chLst">', 'class="chLst" id="chLst">', 1 )}
<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
{sectionHtml}
{combinedHtml}
{secNav}
{pageChapterLinksParagraph}
{makeBottom( level, 'OET', 'section' )}'''
            sectionHtml = addReferenceNavigation(sectionHtml)
            assert checkHtml( f'{rvBible.abbreviation} {BBB} section', sectionHtml )
            assert not filepath.is_file() # Check that we're not overwriting anything
            with open( filepath, 'wt', encoding='utf-8' ) as sectionHtmlFile:
                sectionHtmlFile.write( sectionHtml )
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
                vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(sectionHtml):,} characters written to {filepath}" )

        # Now make the section index file for this book
        BBBindex = availableBBBs.index( BBB )
        leftLink = f'<a title="Previous book: {getOETTidyBBB(availableBBBs[BBBindex-1])}" href="{availableBBBs[BBBindex-1]}.htm#Top">←</a> ' if BBBindex>0 else ''
        rightLink = f' <a title="Next book: {getOETTidyBBB(availableBBBs[BBBindex+1])}" href="{availableBBBs[BBBindex+1]}.htm#Top">→</a>' if BBBindex<len(availableBBBs)-1 else ''
        leftLink, rightLink = oetBookNavigationLinks(availableBBBs, BBB, 'OET', leftLink, rightLink, sectionIndex=True)
        indexFilename = f'{BBB}.htm'
        indexFilepath = folder.joinpath( indexFilename )
        top = makeTop(level, 'OET', 'sectionIndex', f'bySec/{indexFilename}', state,
                metadata=readingIndexMetadata('OET', 'section', state, BBB)) \
                .replace( f'''<a title="{state.BibleNames['OET']}" href="{'../'*2}OET/bySec/{indexFilename}#Top">OET</a>''',
                        f'''<a title="Up to {state.BibleNames['OET']}" href="{'../'*2}OET/">↑OET</a>''' )
        sectionHtmlBits = [f'''<h1>Index of sections for OET {ourTidyBBBwithNotes.replace('YHN','YOHAN')}</h1>''']
        for startC,startV,sectionName,reasonMarker,sectionFilename in state.sectionsListsForHeaders['OET-RV'][BBB]:
            # print( f"HERE8 {BBB} {startC}:{startV} {sectionName=} {reasonMarker=} {sectionFilename=}" )
            reasonName = reasonMarker if 'heading' in reasonMarker or reasonMarker not in SECTION_REASON_NAME_DICT else SECTION_REASON_NAME_DICT[reasonMarker]
            reasonString = '' if reasonName=='Section heading' and not state.TEST_MODE_FLAG else f' ({reasonName})' # Suppress '(Section Heading)' appendages in the list
            sectionNumber = sectionFilename[5:-4] # Section filename is something like 'DAN_S10.htm'
            if 'ms1' in reasonMarker: # Main section heading
                # print( f"MS1 {startC}:{startV}, {sectionName}, {reasonMarker}, {reasonName}, {sectionFilename=}" )
                sectionHtmlBits.append( f'''<p class="mainSectionHeading"><a title="View section {sectionNumber}" href="{sectionFilename}#Top">{'Intro' if startC=='-1' else startC}:{startV} <b>{sectionName}</b>{reasonString}</a></p>''' )
            else:
                pClass = 'sectionHeading' if reasonName in ('section heading','Section heading') else 'alternateHeading'
                if '4' in reasonMarker: # it's our kingdom marker -- add an additional HTML class marker
                    assert sectionName in ('Promised land','Full kingdom','Northern kingdom','Southern kingdom','Both kingdoms'), f"Unexpected OET-RV {BBB} s4 (kingdom) marker: {sectionName}"
                    pClass = f"{pClass} {sectionName.replace( ' ', '' ).replace( 'king', 'King' ).replace( 'land', 'Land' )}"
                sectionHtmlBits.append( f'''<p class="{pClass}"><a title="View section {sectionNumber}" href="{sectionFilename}#Top">{'Intro' if startC=='-1' else startC}:{startV} <b>{sectionName}</b>{reasonString}</a></p>''' )

        sectionHtml = f'''{top}<!--sections page-->
{selectedBookNavListParagraph}
<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<p class="pageNav" id="Top">{leftLink}{getOETTidyBBB( BBB, titleCase=True, allowFourChars=True, insertChar=' ', addNotes=True)} <a title="Go to bottom of page" href=#Bottom>↓</a>{rightLink}</p>
{sectionChapterLinksParagraph.replace( 'class="chLst">', 'class="chLst" id="chLst">', 1 )}
{state.OET_UNFINISHED_WARNING_HTML_PARAGRAPH}
{'\n'.join( sectionHtmlBits )}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img src="{'../'*level}OET-LogoMark-RGB-FullColor.png" alt="OET logo mark" height="15" style="float:right; margin-left:10px;"></a>
{sectionChapterLinksParagraph}
<p class="pageNav">{leftLink}{getOETTidyBBB( BBB, titleCase=True, allowFourChars=True, insertChar=' ', addNotes=True)} <a title="Go to top of page" href=#Top>↑</a>{rightLink}</p>
{makeBottom( level, 'OET', 'sectionIndex' )}'''
        sectionHtml = addReferenceNavigation(sectionHtml)
        assert checkHtml( 'OET section index', sectionHtml )
        assert not indexFilepath.is_file() # Check that we're not overwriting anything
        with open( indexFilepath, 'wt', encoding='utf-8' ) as sectionHtmlFile:
            sectionHtmlFile.write( sectionHtml )
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
            vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(sectionHtml):,} characters written to {indexFilepath}" )

    # Now a single overall index page for sections
    indexFilename = 'index.htm'
    # filenames.append( filename )
    indexFilepath = folder.joinpath( indexFilename )
    top = makeTop(level, 'OET', 'sectionIndex', 'bySec/', state,
            metadata=readingIndexMetadata('OET', 'section', state)) \
            .replace( f'''<a title="{state.BibleNames['OET']}" href="{'../'*2}OET">OET</a>''', 'OET' )
    indexHtml = f'''{top}
<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<h1 id="Top">OET section pages</h1>
{state.OET_UNFINISHED_WARNING_HTML_PARAGRAPH}
<h2>Index of OET books</h2>
{navBookListParagraph}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img src="{'../'*level}OET-LogoMark-RGB-FullColor.png" alt="OET logo mark" height="15" style="float:right; margin-left:10px;"></a>
{makeBottom( level, 'OET', 'sectionIndex' )}'''
    indexHtml = addReferenceNavigation(indexHtml)
    assert checkHtml( 'OET sections index', indexHtml )
    assert not indexFilepath.is_file() # Check that we're not overwriting anything
    with open( indexFilepath, 'wt', encoding='utf-8' ) as sectionHtmlFile:
        sectionHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {indexFilepath}" )

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  createOETSectionPages() finished processing {len(availableBBBs)} OET books: {availableBBBs}." )
# end of createSectionPages.createOETSectionPages


def createNonOETSectionIndexParagraphs( sectionsList, state:State ) -> list[str]:
    """
    Build the list of <p class=…> section-link paragraphs for an 'Index of sections'
        page of a non-OET Bible version (e.g., BSB, NET, T4T…).
    (The OET pseudo-version's own index is built by createOETSectionPages instead.)

    Each sectionsList entry must be a sectionsListsForSections-style tuple:
        (n,startC,startV,endC,endV,sectionName,reasonMarker,contextList,verseEntryList,sectionFilename)

    Every paragraph links to its OWN section page (the sectionFilename from its own tuple) --
        never to a stale last-section filename left over from the section-page creation loop.
    """
    sectionHeadingParagraphs = []
    for _nnn,startC,startV,_endC,_endV,sectionName,reasonMarker,_contextList,_verseEntryList,sectionFilename in sectionsList:
        # Normalise the raw reason marker (e.g., 's1/c') into a descriptive reason name (e.g., 'Section heading')
        reasonName = reasonMarker if 'heading' in reasonMarker or reasonMarker not in SECTION_REASON_NAME_DICT else SECTION_REASON_NAME_DICT[reasonMarker]
        reasonString = '' if reasonName in ('section heading','Section heading') and not state.TEST_MODE_FLAG else f' ({reasonName})' # Suppress '(Section Heading)' appendages in the list
        pClass = 'sectionHeading' if reasonName in ('section heading','Section heading') else 'alternateHeading'
        sectionHeadingParagraphs.append( f'''<p class="{pClass}"><a title="View section" href="{sectionFilename}#Top">{'Intro' if startC=='-1' else startC}:{startV} <b>{sectionName}</b>{reasonString}</a></p>''' )
    return sectionHeadingParagraphs
# end of createSectionPages.createNonOETSectionIndexParagraphs


def createSectionLists( level:int, thisBible, state:State ) -> None:
    """
    Make (or reuse) the state.sectionsListsForSections entries for all books of this Bible version.


    This is deliberately a separate function so that the lists can be prebuilt sequentially
        (before we start creating pages using forked processes -- forked children inherit our state,
        but any changes they make to their copy are lost when they exit).
    Books already present in the lists are skipped, so calling this a second time is cheap.
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"createSectionLists( {level}, {thisBible.abbreviation} )" )
    thisBibleBooksToLoad = state.booksToLoad[thisBible.abbreviation]

    # Firstly make our list of section headings
    # if thisBible.abbreviation != 'OET-RV': # that's been done already in the above function WRONG Might not have been done for all books
    if thisBible.abbreviation != 'OET-RV': # that's been done already by createOETSectionLists
        assert thisBible.abbreviation not in state.sectionsLists, f"{thisBible.abbreviation=} {state.sectionsLists.keys()=}"
        if thisBible.abbreviation not in state.sectionsListsForSections:
            state.sectionsListsForSections[thisBible.abbreviation] = {}
    for BBB in state.BBBsToProcess[thisBible.abbreviation]:
        NT = bos_books_codes_py.is_new_testament_nr( BBB )
        # if thisBible.abbreviation=='OET-LV' \
        # and BBB in ('FRT','INT','NUM','SA1','SA2','CH1','EZR','NEH','JOB','SNG','JER','DAN'):
        #     logging.critical( f"AA Skipped OET sections difficult book: OET-LV {BBB}")
        #     continue # Too many problems for now
        if thisBibleBooksToLoad not in (['ALL'],['NT']) \
        and BBB not in state.booksToLoad[thisBible.abbreviation]:
            logging.critical( f"VV Skipped sections difficult book: {thisBible.abbreviation} {BBB}")
            continue # Only create pages for the requested books
        if BBB in state.sectionsListsForSections[thisBible.abbreviation]:
            continue # We've already done it
        bkObject = thisBible[BBB]
        state.sectionsListsForSections[thisBible.abbreviation][BBB] = []
        for n,(startCV, sectionIndexEntry) in enumerate( bkObject._SectionIndex.items() ):
            # if thisBible.abbreviation == 'BSB' and BBB=='PSA':
            #     dPrint( 'Normal', DEBUGGING_THIS_MODULE, f"{thisBible.abbreviation} {NEWLINE}createSectionPages {n}: {BBB}_{startCV} {type(sectionIndexEntry)} {sectionIndexEntry=}" )
            sectionName, reasonMarker = sectionIndexEntry.getSectionNameReason()
            if '<span class="add"' in sectionName: # e.g., from \d psalm titles -- flatten to plain text for our section lists
                sectionName = removeAddSpanFormatting( sectionName )
            if 'OET' in thisBible.abbreviation:
                sectionName = sectionName.replace( "'", "’" ) # Replace apostrophes
            if BibleOrgSysGlobals.verbosityLevel >= 4: dPrint( 'Verbose', DEBUGGING_THIS_MODULE,  f"{sectionName=} {reasonMarker=}" )
            # reasonName = SECTION_REASON_NAME_DICT[reasonMarker]
            startC,startV = startCV
            endC,endV = sectionIndexEntry.getEndCV()
            verseEntryList, contextList = bkObject._SectionIndex.getSectionEntriesWithContext( startCV )
            sectionFilename = f'{BBB}_S{n}.htm'
            state.sectionsListsForSections[thisBible.abbreviation][BBB].append( (n,startC,startV,endC,endV,sectionName,reasonMarker,contextList,verseEntryList,sectionFilename) )
        assert len(state.sectionsListsForSections[thisBible.abbreviation][BBB]) >= len(bkObject._SectionIndex)
# end of createSectionPages.createSectionLists


def createSectionPages( level:int, folder:Path, thisBible, state:State ) -> list[str]:
    """
    This creates a page for each section for all versions other than 'OET' (dual columns)
                                which is considerably more complex (above).
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"createSectionPages( {level}, {folder}, {thisBible.abbreviation} )" )
    assert thisBible.abbreviation != 'OET'
    assert thisBible.discoveryResults['ALL']['haveSectionHeadings']

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  createSectionPages( {level}, {folder}, {thisBible.abbreviation} )…" )
    try: os.makedirs( folder )
    except FileExistsError: pass # they were already there

    thisBibleBooksToLoad = state.booksToLoad[thisBible.abbreviation]
    navBookListParagraph = makeBookNavListParagraph(state.BBBLinks[thisBible.abbreviation], thisBible.abbreviation, state )

    # Make sure we have our list of section headings
    #   (normally prebuilt earlier by the sequential pass in createSitePages -- this call is then cheap)
    createSectionLists( level, thisBible, state )

    availableBBBs = []
    for BBB in state.BBBsToProcess[thisBible.abbreviation]:
        availableBBBs.append( BBB )

    # Now, make the actual pages
    for BBB in state.BBBsToProcess[thisBible.abbreviation]:
        NT = bos_books_codes_py.is_new_testament_nr( BBB )
        ourTidyBBB = bookAbbreviation( BBB, thisBible.abbreviation )
        ourTidyBBBwithNotes = bookAbbreviation( BBB, thisBible.abbreviation, addNotes=True )
        # dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"{thisBible.abbreviation} {BBB=} {state.BBBsToProcess[thisBible.abbreviation]}/{len(state.BBBsToProcess[thisBible.abbreviation])}")

        # if thisBible.abbreviation=='OET-LV' \
        # and BBB in ('FRT','INT','NUM','SA1','SA2','CH1','EZR','NEH','JOB','SNG','JER','DAN'):
        #     logging.critical( f"AA Skipped OET sections difficult book: OET-LV {BBB}")
        #     continue # Too many problems for now
        if thisBible.abbreviation in state.booksToLoad \
        and 'ALL' not in state.booksToLoad[thisBible.abbreviation] \
        and BBB not in state.booksToLoad[thisBible.abbreviation]:
            logging.critical( f"VV Skipped sections difficult book: {thisBible.abbreviation} {BBB}")
            continue # Only create pages for the requested books

        selectedBookNavListParagraph = makeBookNavListParagraph(state.BBBLinks[thisBible.abbreviation], thisBible.abbreviation, state, currentBBB=BBB)
        numChapters = thisBible.getNumChapters( BBB )
        # if numChapters >= 1:
        #     chapterLinks = [f'<a title="Choose “book”" href="./">{ourTidyBBB}</a>']
        #     if thisBible.discoveryResults[BBB]['haveIntroductoryText']:
        #         chapterLinks.append( f'<a title="View document introduction" href="{BBB}_Intro.htm#Top">Intro</a>' )
        #     for c in range( 1, numChapters+1 ):
        #         chapterLinks.append( f'<a title="View chapter page instead" href="../byC/{BBB}_C{c}.htm#Top">{'Sg' if 'OET' in thisBible.abbreviation and BBB=='PSA' else 'Ps' if BBB=='PSA' else 'C'}{c}</a>' )
        #     chapterLinksParagraph = f'<p class="chLst">{" ".join( chapterLinks )}</p><!--chLst-->' if chapterLinks else ''
        # else:
        #     # c = '0' # TODO: for now
        #     chapterLinksParagraph = ''

        sectionChapterLinks = [f'<a title="Choose “book”" href="./">{ourTidyBBBwithNotes}</a>']
        if numChapters >= 1:
            if thisBible.discoveryResults[BBB]['haveIntroductoryText']:
                sectionChapterLinks.append( f'<a title="View document introduction" href="{BBB}_S1.htm#Top">Intro</a>' )
            for c in range( 1, numChapters+1 ):
                C = str( c )
                target = sectionChapterTarget(thisBible.abbreviation, BBB, C, state)
                sectionChapterLinks.append( f'<a title="Select section by chapter number" href="{target}">{'Sg' if BBB=='PSA' else 'C'}{C}</a>' )
        else:
            c = '0' # TODO: for now
            sectionChapterLinksParagraph = ''
        sectionChapterLinksParagraph = f'<p class="chLst">{" ".join( sectionChapterLinks )}</p><!--chLst-->'

        if BibleOrgSysGlobals.verbosityLevel >= 4: dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"{thisBible.abbreviation} {type(thisBible[BBB]._SectionIndex)=} {thisBible[BBB]._SectionIndex=}" )
        if not thisBible[BBB]._SectionIndex: # no sections in this book, e.g., FRT
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
                vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"No section headings in {thisBible.abbreviation} {BBB} -- skipping section pages" )
            sectionFilename = f'{BBB}.htm'
            filepath = folder.joinpath( sectionFilename )
            name = metadataBookName(BBB, thisBible.abbreviation)
            top = makeTop(level, thisBible.abbreviation, 'section', f'bySec/{sectionFilename}', state, metadata=(
                    f'{name} — section index | {thisBible.abbreviation}', f'{state.BibleNames[thisBible.abbreviation]} has no section headings for {name}.')) \
                    .replace( f'''<a title="{state.BibleNames[thisBible.abbreviation]}" href="{'../'*level}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/bySec/{sectionFilename}#Top">{thisBible.abbreviation}</a>''',
                            f'''<a title="Up to {state.BibleNames[thisBible.abbreviation]}" href="{'../'*level}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/">↑{thisBible.abbreviation}</a>''' )
            sectionHtml = f'<h1 id="Top">{thisBible.abbreviation} {ourTidyBBBwithNotes} has NO section headings</h1>'

            sectionHtml = f'''{top}<!--no sections page-->
{selectedBookNavListParagraph}
{f'<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>\n' if 'OET' in thisBible.abbreviation else ''}{sectionHtml}
{makeBottom( level, thisBible.abbreviation, 'section' )}'''
            sectionHtml = addReferenceNavigation(sectionHtml)
            assert checkHtml( f'{thisBible.abbreviation} {BBB} section', sectionHtml )
            assert not filepath.is_file() # Check that we're not overwriting anything
            with open( filepath, 'wt', encoding='utf-8' ) as sectionHtmlFile:
                sectionHtmlFile.write( sectionHtml )
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
                vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(sectionHtml):,} characters written to {filepath}" )
            continue

        # First, get our list of sections
        numBBBSections = len(thisBible[BBB]._SectionIndex)
        # bkObject = thisBible[BBB]
        # state.sectionsListsForSections[thisBible.abbreviation][BBB] = []
        # for n,(startCV, sectionIndexEntry) in enumerate( bkObject._SectionIndex.items() ):
        #     # dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"{thisBible.abbreviation} {NEWLINE*2}createSectionPages {n}: {BBB}_{startC}:{startV} {type(sectionIndexEntry)} ({len(sectionIndexEntry)}) {sectionIndexEntry=}" )
        #     sectionName, reasonMarker = sectionIndexEntry.getSectionNameReason()
        #     dPrint( 'Verbose', DEBUGGING_THIS_MODULE,  f"{sectionName=} {reasonMarker=}" )
        #     reasonName = REASON_NAME_DICT[reasonMarker]
        #     startC,startV = startCV
        #     endC,endV = sectionIndexEntry.getEndCV()
        #     verseEntryList, contextList = bkObject._SectionIndex.getSectionEntriesWithContext( startCV )
        #     sectionFilename = f'{BBB}_S{n}.htm'
        #     state.sectionsListsForSections[thisBible.abbreviation][BBB].append( (startC,startV,endC,endV,sectionName,reasonName,contextList,verseEntryList,sectionFilename) )

        # Now, make the actual pages
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 3:
            vPrint( 'Info', DEBUGGING_THIS_MODULE, f"    Creating section pages for {thisBible.abbreviation} {BBB}…" )
        documentLink = f'<a title="Whole document view" href="../byDoc/{BBB}.htm#Top">{ourTidyBBBwithNotes}</a>'
        sectionIndexLink = f'<a title="Go up to section index" href="{BBB}.htm#Top">⌂</a> '
        detailsLink = f''' <a title="Show details about this work" href="{'../'*(level-1)}details.htm#Top">©</a>'''
        for n,startC,startV,endC,endV,sectionName,reasonMarker,contextList,verseEntryList,sectionFilename in state.sectionsListsForSections[thisBible.abbreviation][BBB]:
            if endC == '?': # Then these are the OET-RV additional/alternative headings
                assert thisBible.abbreviation == 'OET-RV'
                assert endV == '?'
                continue
            reasonName = SECTION_REASON_NAME_DICT[reasonMarker]
            if sectionName.startswith( 'Psalms '):
                # print( f"{thisBible.abbreviation} {sectionName=}" )
                sectionName = sectionName.replace( 'Psalms', 'Song' if 'OET' in thisBible.abbreviation else 'Psalm' )
            startChapterLink = f'''<a title="Chapter view" href="../byC/{BBB}_{'Intro' if startC=='-1' else f'C{startC}'}.htm#Top">{'Intro' if startC=='-1' else startC}</a>'''
            endChapterLink = f'''<a title="Chapter view" href="../byC/{BBB}_{'Intro' if endC=='-1' else f'C{endC}'}.htm#Top">{'Intro' if endC=='-1' else endC}</a>'''
            leftLink = f'<a title="Previous section" href="{BBB}_S{n-1}.htm#Top">←</a> ' if n>0 else ''
            rightLink = f' <a title="Next section" href="{BBB}_S{n+1}.htm#Top">→</a>' if n<numBBBSections-1 else ''
            twoColumnLink = f''' <a title="2-column view" href="{'../'*level}OET/bySec/{sectionFilename}#Top">⇔</a>''' if thisBible.abbreviation=='OET-RV' else '' # Same section files as OET
            relatedLink = f''' <a title="Related section view" href="{'../'*level}rel/{BBB}/{sectionFilename}#Top">‴</a>''' if thisBible.abbreviation=='OET-RV' else ''
            parallelLink = f''' <a title="Parallel verse view" href="{'../'*level}par/{BBB}/C{'1' if startC=='-1' else startC}V{startV}.htm#Top">║</a>'''
            interlinearLink = f''' <a title="Interlinear verse view" href="{'../'*level}ilr/{BBB}/C{'1' if startC=='-1' else startC}V{startV}.htm#Top">═</a>''' if BBB in state.booksToLoad['OET'] else ''

            sectionHtml = f'''<h1 id="Top"><span title="{state.BibleNames[thisBible.abbreviation]}">{thisBible.abbreviation}</span> by section {ourTidyBBBwithNotes} {'Intro' if startC=='-1' else startC}:{startV}</h1>
<p class="secNav">{sectionIndexLink}{leftLink}{documentLink} {startChapterLink}:{startV}–{endChapterLink}:{endV}{rightLink}{twoColumnLink}{relatedLink}{parallelLink}{interlinearLink}{detailsLink}</p>
{f'{state.JAMES_NAME_NOTE_HTML_PARAGRAPH}{NEWLINE}' if 'OET' in thisBible.abbreviation and BBB=='JAM' else ''}{f'{state.RV_ONLY_WARNING_HTML_PARAGRAPH}{NEWLINE}' if thisBible.abbreviation=='OET-RV' else f'{state.LV_ONLY_WARNING_HTML_PARAGRAPH}{NEWLINE}' if thisBible.abbreviation=='OET-LV' else ''}{f'{state.BLACK_LETTER_FONT_HTML_PARAGRAPH}{NEWLINE}' if thisBible.abbreviation=='KJB-1611' else ''}<h1>{sectionName}</h1>'''
            textHtml = convertVerseEntryListToHtml( level, thisBible.abbreviation, (BBB,startC), 'section', contextList, verseEntryList, basicOnly=False, state=state, livenWordLinks=isinstance( thisBible, ESFMBible ) or thisBible.abbreviation in ('BSB','MSB'), colouriseWordClasses=False, addNoLinkYetSpans=False )
            # textHtml = livenIORs( BBB, textHtml, sections )
            if thisBible.abbreviation == 'OET-RV':
                textHtml = f'''{do_OET_RV_HTMLcustomisations( f'SectionB={BBB}_{startC}', textHtml )}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img src="{'../'*level}OET-LogoMark-RGB-FullColor.png" alt="OET logo mark" height="15" style="float:right; margin-left:10px;"></a>'''
                # if obiHtml := getOpenBibleImages( level, 'section', BBB, startC, startV, endC, endV, state.preloadedBibles['OET-RV'], state ):
                #     textHtml = f'{obiHtml}\n{textHtml}'
                #     state.sectionsWithImages[BBB].append( n )
            elif thisBible.abbreviation == 'OET-LV':
                textHtml = f'''{do_OET_LV_HTMLcustomisations( f'SectionB={BBB}_{startC}', textHtml )}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img src="{'../'*level}OET-LogoMark-RGB-FullColor.png" alt="OET logo mark" height="15" style="float:right; margin-left:10px;"></a>'''
            elif thisBible.abbreviation == 'LSV':
                textHtml = do_LSV_HTMLcustomisations( f'SectionB={BBB}_{startC}', textHtml )
            elif thisBible.abbreviation == 'T4T':
                textHtml = do_T4T_HTMLcustomisations( f'SectionB={BBB}_{startC}', textHtml )
            elif thisBible.abbreviation == 'KJB-1611':
                textHtml = textHtml.replace( 'class="add"', 'class="add_KJB-1611"' )
            sectionHtml = f'''{sectionHtml}{textHtml}
<p class="secNav">{sectionIndexLink}{leftLink}{documentLink} {startChapterLink}:{startV}–{endChapterLink}:{endV}{rightLink}{twoColumnLink}{relatedLink}{parallelLink}{interlinearLink}{detailsLink}</p><!--secNave-->'''

            sectionHtml = mapHtmlLinks(sectionHtml, thisBible.abbreviation, level, state, segmentType='section', reference=(BBB,startC,startV))
            filepath = folder.joinpath( sectionFilename )
            pageChapterLinksParagraph = sectionChapterLinksParagraph.replace(
                f' <a title="View document introduction" href="{sectionFilename}#Top">Intro</a>', '' )
            top = makeTop(level, thisBible.abbreviation, 'section', f'bySec/{BBB}.htm#C{startC}V{startV}', state,
                    metadata=sectionMetadata(thisBible.abbreviation, BBB, startC, startV, endC, endV, sectionName)) \
                    .replace( f'''<a title="{state.BibleNames[thisBible.abbreviation]}" href="{'../'*2}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/bySec/{sectionFilename}#Top">{thisBible.abbreviation}</a>''',
                            f'''<a title="Up to {state.BibleNames[thisBible.abbreviation]}" href="{'../'*2}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/">↑{thisBible.abbreviation}</a>''' )
            sectionHtml = f'''{top}<!--section page-->
{selectedBookNavListParagraph}
{pageChapterLinksParagraph.replace( 'class="chLst">', 'class="chLst" id="chLst">', 1 )}
{sectionHtml}
{pageChapterLinksParagraph}
{makeBottom( level, thisBible.abbreviation, 'section' )}'''
            sectionHtml = addReferenceNavigation(sectionHtml)
            assert checkHtml( f'{thisBible.abbreviation} {BBB} section', sectionHtml )
            assert not filepath.is_file() # Check that we're not overwriting anything
            with open( filepath, 'wt', encoding='utf-8' ) as sectionHtmlFile:
                sectionHtmlFile.write( sectionHtml )
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
                vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(sectionHtml):,} characters written to {filepath}" )

        # Now make the section index file for this book
        BBBindex = availableBBBs.index( BBB )
        leftLink = f'<a title="Previous book: {bookAbbreviation(availableBBBs[BBBindex-1], thisBible.abbreviation)}" href="{availableBBBs[BBBindex-1]}.htm#Top">←</a> ' if BBBindex>0 else ''
        rightLink = f' <a title="Next book: {bookAbbreviation(availableBBBs[BBBindex+1], thisBible.abbreviation)}" href="{availableBBBs[BBBindex+1]}.htm#Top">→</a>' if BBBindex<len(availableBBBs)-1 else ''
        leftLink, rightLink = oetBookNavigationLinks(availableBBBs, BBB, thisBible.abbreviation, leftLink, rightLink, sectionIndex=True)
        indexFilename = f'{BBB}.htm'
        indexFilepath = folder.joinpath( indexFilename )
        top = makeTop(level, thisBible.abbreviation, 'sectionIndex', f'bySec/{indexFilename}', state,
                metadata=readingIndexMetadata(thisBible.abbreviation, 'section', state, BBB)) \
                .replace( f'''<a title="{state.BibleNames[thisBible.abbreviation]}" href="{'../'*2}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/bySec/{indexFilename}#Top">{thisBible.abbreviation}</a>''',
                        f'''<a title="Up to {state.BibleNames[thisBible.abbreviation]}" href="{'../'*2}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/">↑{thisBible.abbreviation}</a>''' )
        sectionHtmlBits = [f'<h1>Index of sections for {thisBible.abbreviation} {ourTidyBBBwithNotes}</h1>']
        if thisBible.abbreviation=='OET-RV' and BBB in state.sectionsListsForHeaders['OET-RV']:
            for startC,startV,sectionName,reasonMarker,sectionFilename in state.sectionsListsForHeaders['OET-RV'][BBB]:
                # print( f"HERE8 {BBB} {startC}:{startV} {sectionName=} {reasonMarker=} {sectionFilename=}" )
                reasonName = reasonMarker if 'heading' in reasonMarker or reasonMarker not in SECTION_REASON_NAME_DICT else SECTION_REASON_NAME_DICT[reasonMarker]
                reasonString = '' if reasonName=='Section heading' and not state.TEST_MODE_FLAG else f' ({reasonName})' # Suppress '(Section Heading)' appendages in the list
                sectionNumber = sectionFilename[5:-4] # Section filename is something like 'DAN_S10.htm'
                if 'ms1' in reasonMarker: # Main section heading
                    # print( f"MS1 {startC}:{startV}, {sectionName}, {reasonMarker}, {reasonName}, {sectionFilename=}" )
                    sectionHtmlBits.append( f'''<p class="mainSectionHeading"><a title="View section {sectionNumber}" href="{sectionFilename}#Top">{'Intro' if startC=='-1' else startC}:{startV} <b>{sectionName}</b>{reasonString}</a></p>''' )
                else:
                    pClass = 'sectionHeading' if reasonName in ('section heading','Section heading') else 'alternateHeading'
                    if '4' in reasonMarker: # it's our kingdom marker -- add an additional HTML class marker
                        assert sectionName in ('Promised land','Full kingdom','Northern kingdom','Southern kingdom','Both kingdoms'), f"Unexpected OET-RV {BBB} s4 (kingdom) marker: {sectionName}"
                        pClass = f"{pClass} {sectionName.replace( ' ', '' ).replace( 'king', 'King' ).replace( 'land', 'Land' )}"
                    sectionHtmlBits.append( f'''<p class="{pClass}"><a title="View section {sectionNumber}" href="{sectionFilename}#Top">{'Intro' if startC=='-1' else startC}:{startV} <b>{sectionName}</b>{reasonString}</a></p>''' )
        else: # not OET-RV or don't seem to have section headings in state.sectionsListsForHeaders
            # NOTE: word 'Alternate ' is handled within the normalised reason names in the helper
            sectionHtmlBits += createNonOETSectionIndexParagraphs( state.sectionsListsForSections[thisBible.abbreviation][BBB], state )
        sectionHtml = f'''{top}<!--sections page-->
{selectedBookNavListParagraph}
{f'<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>\n' if 'OET' in thisBible.abbreviation else ''}<p class="pageNav" id="Top">{leftLink}{ourTidyBBBwithNotes} <a title="Go to bottom of page" href=#Bottom>↓</a>{rightLink}</p>
{sectionChapterLinksParagraph.replace( 'class="chLst">', 'class="chLst" id="chLst">', 1 )}{f'{NEWLINE}{state.JAMES_NAME_NOTE_HTML_PARAGRAPH}' if 'OET' in thisBible.abbreviation and BBB=='JAM' else ''}{f'{NEWLINE}{state.RV_ONLY_WARNING_HTML_PARAGRAPH}' if thisBible.abbreviation=='OET-RV' else f'{NEWLINE}{state.LV_ONLY_WARNING_HTML_PARAGRAPH}' if thisBible.abbreviation=='OET-LV' else ''}{f'{NEWLINE}{state.BLACK_LETTER_FONT_HTML_PARAGRAPH}' if thisBible.abbreviation=='KJB-1611' else ''}
{'\n'.join( sectionHtmlBits )}
{sectionChapterLinksParagraph}
<p class="pageNav">{leftLink}{ourTidyBBBwithNotes} <a title="Go to top of page" href=#Top>↑</a>{rightLink}</p>
{makeBottom( level, thisBible.abbreviation, 'sectionIndex' )}'''
        sectionHtml = addReferenceNavigation(sectionHtml)
        assert checkHtml( f'{thisBible.abbreviation} section index', sectionHtml )
        assert not indexFilepath.is_file() # Check that we're not overwriting anything
        with open( indexFilepath, 'wt', encoding='utf-8' ) as sectionHtmlFile:
            sectionHtmlFile.write( sectionHtml )
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
            vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(sectionHtml):,} characters written to {indexFilepath}" )

    # Now an overall index for sections
    sectionFilename = 'index.htm'
    # filenames.append( filename )
    indexFilepath = folder.joinpath( sectionFilename )
    top = makeTop(level, thisBible.abbreviation, 'sectionIndex', 'bySec/', state,
            metadata=readingIndexMetadata(thisBible.abbreviation, 'section', state)) \
            .replace( f'''<a title="{state.BibleNames[thisBible.abbreviation]}" href="{'../'*2}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}">{thisBible.abbreviation}</a>''', thisBible.abbreviation )
    indexHtml = f'''{top}
{f'<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>\n' if 'OET' in thisBible.abbreviation else ''}<h1 id="Top">{thisBible.abbreviation} section pages</h1>{f'{NEWLINE}{state.JAMES_NAME_NOTE_HTML_PARAGRAPH}' if 'OET' in thisBible.abbreviation and BBB=='JAM' else ''}{f'{NEWLINE}{state.RV_ONLY_WARNING_HTML_PARAGRAPH}' if thisBible.abbreviation=='OET-RV' else f'{NEWLINE}{state.LV_ONLY_WARNING_HTML_PARAGRAPH}' if thisBible.abbreviation=='OET-LV' else ''}{f'{NEWLINE}{state.BLACK_LETTER_FONT_HTML_PARAGRAPH}' if thisBible.abbreviation=='KJB-1611' else ''}
<h2>Index of {thisBible.abbreviation} books</h2>
{navBookListParagraph}
{makeBottom( level, thisBible.abbreviation, 'sectionIndex' )}'''
    indexHtml = addReferenceNavigation(indexHtml)
    assert checkHtml( f'{thisBible.abbreviation} sections index', indexHtml )
    assert not indexFilepath.is_file() # Check that we're not overwriting anything
    with open( indexFilepath, 'wt', encoding='utf-8' ) as sectionHtmlFile:
        sectionHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {indexFilepath}" )

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  createSectionPages() finished processing {len(availableBBBs)} {thisBible.abbreviation} books: {availableBBBs}." )
    # return filenames
# end of createSectionPages.createSectionPages


def sectionChapterTarget(versionAbbreviation, BBB, C, state):
    """Chapter starts can be heading-only sections without a chapter/verse anchor."""
    sectionNumber = findSectionNumber(versionAbbreviation, BBB, C, '1', state)
    if sectionNumber is None:
        return f'../byC/{BBB}_C{C}.htm#Top'
    section = state.sectionsListsForSections[versionAbbreviation][BBB][sectionNumber]
    anchor = 'Top' if str(section[1]) == str(C) else f'C{C}V1'
    return f'{section[9]}#{anchor}'


def findSectionNumber( versionAbbreviation:str, refBBB:str, refC:str, refV:str, state:State ) -> int|None:
    """
    Given a BCV reference and a Bible that has s1 section headings,
        return the section number containing the given reference.

    The implementation now lives in the Rust openbibledata_rust extension
        (see createPages/Rust/src/section_numbers.rs);
        this wrapper is kept so that all existing callers
        (including the Rust livening code that calls back into this module)
        can keep using exactly the same interface.
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"findSectionNumber( {versionAbbreviation}, {refBBB} {refC}:{refV} )" )
    return rustFindSectionNumber( versionAbbreviation, refBBB, refC, refV, state )
# end of createSectionPages.findSectionNumber


def briefDemo() -> None:
    """
    Main program to handle command line parameters and then run what they want.
    """
    BibleOrgSysGlobals.introduceProgram( __name__, PROGRAM_NAME_VERSION, LAST_MODIFIED_DATE )

    # Demo the createSectionPages object
    pass
# end of createSectionPages.briefDemo

def fullDemo() -> None:
    """
    Full demo to check class is working
    """
    BibleOrgSysGlobals.introduceProgram( __name__, PROGRAM_NAME_VERSION, LAST_MODIFIED_DATE )

    # Demo the createSectionPages object
    pass
# end of createSectionPages.fullDemo

if __name__ == '__main__':
    from multiprocessing import freeze_support
    freeze_support() # Multiprocessing support for frozen Windows executables

    # Configure basic Bible Organisational System (BOS) set-up
    parser = BibleOrgSysGlobals.setup( SHORT_PROGRAM_NAME, PROGRAM_VERSION, LAST_MODIFIED_DATE )
    BibleOrgSysGlobals.addStandardOptionsAndProcess( parser )

    fullDemo()

    BibleOrgSysGlobals.closedown( PROGRAM_NAME, PROGRAM_VERSION )
# end of createSectionPages.py
