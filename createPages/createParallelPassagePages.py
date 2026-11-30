#!/usr/bin/env -S uv run
# -\*- coding: utf-8 -\*-
# SPDX-FileCopyrightText: © 2024 Robert Hunt <Freely.Given.org+OBD@gmail.com>
# SPDX-License-Identifier: CC0-1.0
#
# createParallelPassagePages.py
#
# Module handling OpenBibleData createParallelPassagePages functions
#
# Copyright (C) 2024-2026 Robert Hunt
# Author: Robert Hunt <Freely.Given.org+OBD@gmail.com>
# This source code is marked with CC0 1.0 Universal.
#    To view a copy of this license, visit http://creativecommons.org

"""
Module handling createParallelPassagePages functions.

CHANGELOG:
    2024-01-14 First attempt
    2024-11-20 Try to prevent some duplicate cross-references
    2025-04-25 Allow for /r field that's not a true section reference (e.g., at top of Psalm 43)
    2026-01-07 Added OET Logo
    2026-08-22 Import convertVerseEntryListToHtml directly from openbibledata_rust (convert.py deleted)
    2026-08-25 The OETHandlers functions are now imported from the Rust openbibledata_rust module (the Python OETHandlers.py was deleted).
    2026-09-03 Stop applying the Heb/Grk grammatical colourisation classes on parallel-passage pages because their CSS doesn't style them -- the shared dark-mode rules were painting those words unreadably.
    2026-09-04 Disable the TEST_MODE 'noLinkYet' highlighting on parallel-passage (rel) pages (OET-RV only, no OET-LV), via addNoLinkYetSpans=False.
    2026-09-15 ESFM word-link livening is now fused (single-pass) into openbibledata_rust.convertVerseEntryListToHtml via its new livenWordLinks/colouriseWordClasses/addNoLinkYetSpans keyword args, so the old livenOETWordLinks calls in the three parallel-passage hot paths have been removed.
    2026-09-24 Added extra warning as OET-RV is shown alone here
    2026-10-30 Add expandable mapped LV counterparts and repair section context links.
    2026-11-01 Retain the current passage when switching version or reading mode.
    2026-11-03 Generate static chapter/verse navigation before writing each page.
    2026-11-04 Keep matching LV passages before the RV footnote and cross-reference separators.
    2026-11-05 Identify related-passage pages by section range and heading in the page head.
    2026-11-05 Identify related passages pages and their book indexes in search metadata.
    2026-11-19 List the UBS parallel passages and OT quotations on related-passage pages.
    2026-11-22 Drop the parentheses around traditional names in OET book-link hover titles.
    2026-11-27 Show any traditional book abbreviation in the related-passage headings and navigation bars, e.g., '2 Kef (2 Pet)'.
"""
from pathlib import Path
import os
import logging
import re

import BibleOrgSys.BibleOrgSysGlobals as BibleOrgSysGlobals
from BibleOrgSys.BibleOrgSysGlobals import fnPrint, vPrint, dPrint
import BibleOrgSys.Formats.ESFMBible as ESFMBible
from bible_organisational_system import InternalBibleEntryList, getSmallLeadingInt
import bos_books_codes_py

from settings import State, reorderBooksForOETVersions
from oetPassages import renderOETLVPassage, _namespaceIds
from referencePassages import passageContextHref, _externaliseExcerptJumps
from pageMetadata import sectionMetadata, studyIndexMetadata
from navigation import scriptureLink, bookName
from Bibles import getVerseDataListForReference
from bibleNavigation import addReferenceNavigation
from ubsStudyLinks import ubsSectionParallelsHtml
from html import do_OET_RV_HTMLcustomisations, do_OET_LV_HTMLcustomisations, \
                    do_LSV_HTMLcustomisations, do_T4T_HTMLcustomisations, \
                    removeDuplicateCVids, \
                    makeTop, makeBottom, makeBookNavListParagraph, checkHtml
from openbibledata_rust import convertVerseEntryListToHtml, getOETTidyBBB, getOETBookName, getBBBFromOETBookName


LAST_MODIFIED_DATE = '2026-11-22' # by RJH
SHORT_PROGRAM_NAME = "createParallelPassagePages"
PROGRAM_NAME = "OpenBibleData createParallelPassagePages functions"
PROGRAM_VERSION = '0.46'
PROGRAM_NAME_VERSION = f'{SHORT_PROGRAM_NAME} v{PROGRAM_VERSION}'

DEBUGGING_THIS_MODULE = False

NEWLINE = '\n'
EM_SPACE = ' '
# NARROW_NON_BREAK_SPACE = ' '


# PARALLEL_FILE_LOCATION = Path( '../ParallelPassages.tsv' )
ONLY_MAKE_PAGES_WHICH_HAVE_PARALLELS = False # The prev/next links aren't yet correct if this option is selected


PARALLEL_VERSE_TABLE = {}
def createParallelPassagePages( level:int, folder:Path, state:State ) -> bool:
    """
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"createParallelPassagePages( {level}, {folder}, {state.BibleVersions} )" )
    assert level == 1

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"\ncreateParallelPassagePages( {level}, {folder}, {state.BibleVersions} )" )
    try: os.makedirs( folder )
    except FileExistsError: pass # they were already there


    # Prepare the book links
    availableRelatedBBBs = []
    availableRelatedBBBLinks = []
    rvBible = state.preloadedBibles['OET-RV']
    for BBB in reorderBooksForOETVersions( state.OET_RV_BOOK_LIST ): #state.allBBBs ):
        try:
            _numBBBSections = len( rvBible[BBB]._SectionIndex )
        except KeyError:
            logging.error( f"createParallelPassagePages found no section index for OET-RV {BBB}" )
            continue
        if not rvBible[BBB]._SectionIndex: # no sections in this book, e.g., FRT
            continue

        if ONLY_MAKE_PAGES_WHICH_HAVE_PARALLELS:
            verseEntryList, _contextList = rvBible.getContextVerseData( (BBB,) )
            for entry in verseEntryList:
                if entry.getMarker() == 'r':
                    availableRelatedBBBs.append( BBB )
                    ourTidyBBB = getOETTidyBBB( BBB )
                    availableRelatedBBBLinks.append( f'''<a title="{bookName(BBB,'OET')}" href="{BBB}/">{ourTidyBBB}</a>''' )
                    break
        else: # make pages for all books, even ones without section cross-references
            availableRelatedBBBs.append( BBB )
            ourTidyBBB = getOETTidyBBB( BBB )
            availableRelatedBBBLinks.append( f'''<a title="{bookName(BBB,'OET')}" href="{BBB}/">{ourTidyBBB}</a>''' )
    # Now create the actual section-reference pages
    for BBB in reorderBooksForOETVersions( state.OET_RV_BOOK_LIST ): #state.allBBBs ):
        if BBB in availableRelatedBBBs:
            createSectionCrossReferencePagesForBook( level, folder, rvBible, BBB, availableRelatedBBBLinks, state )

    # Create index page
    filename = 'index.htm'
    filepath = folder.joinpath( filename )
    top = makeTop(level, 'OET', 'relatedSectionIndex', None, state,
            metadata=studyIndexMetadata('Related passages'))
    indexHtml = f'''{top}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
<h1 id="Top">Related passage pages</h1>
<h2>Index of books</h2>
{state.OET_UNFINISHED_WARNING_HTML_PARAGRAPH}
{makeBookNavListParagraph(availableRelatedBBBLinks, 'Related OET-RV', state )}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img src="{'../'*level}OET-LogoMark-RGB-FullColor.png" alt="OET logo mark" height="15" style="float:right; margin-left:10px;"></a>
{makeBottom( level, 'OET', 'relatedSectionIndex' )}'''
    indexHtml = addReferenceNavigation(indexHtml)
    assert checkHtml( 'relatedSectionIndex', indexHtml )
    assert not filepath.is_file() # Check that we're not overwriting anything
    with open( filepath, 'wt', encoding='utf-8' ) as indexHtmlFile:
        indexHtmlFile.write( indexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(indexHtml):,} characters written to {filepath}" )

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  createParallelPassagePages() finished processing {len(state.allBBBs)} books: {state.allBBBs}" )
    return True
# end of createParallelPassagePages.createParallelPassagePages


# def loadSynopticVerseTable() -> bool:
#     """
#     """
#     global PARALLEL_VERSE_TABLE
#     fnPrint( DEBUGGING_THIS_MODULE, f"loadSynopticVerseTable()" )

#     # Load the file of links
#     pastPassageRef = None
#     numLinks = 0
#     with open ( PARALLEL_FILE_LOCATION, 'rt', encoding='utf-8' ) as tsv_file:
#         for j,line in enumerate( tsv_file ):
#             line = line.rstrip( '\n' )
#             dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"{j}: {line}" )
#             if not line or line.startswith( '#' ): continue
#             if j == 0:
#                 assert line == 'PassageRef\tVerseRef\tRef1\tRef2\tRef3'
#             else:
#                 bits = line.split( '\t' )
#                 assert 3 <= len(bits) <= 5
#                 passageRef, verseRef, ref1, = bits[0:3]
#                 ref2 = bits[3] if len(bits)>3 else None
#                 ref3 = bits[4] if len(bits)>4 else None
#                 if passageRef:
#                     assert passageRef.strip() == passageRef
#                     passageRef1, passageRef2 = passageRef.split( '-' )
#                     BBB, CV = passageRef1.split( '_' )
#                     assert len(BBB) == 3
#                     C, V = CV.split( ':' )
#                     assert C.isdigit() and V.isdigit()
#                     lastPassageRef = (BBB,C,V)
#                     if BBB not in PARALLEL_VERSE_TABLE:
#                         PARALLEL_VERSE_TABLE[BBB] = {}
#                 else: assert lastPassageRef

#                 assert verseRef and verseRef.strip() == verseRef
#                 verseBBB, verseCV = verseRef.split( '_' )
#                 assert '-' not in verseCV # Must be individual verses from inside the passage
#                 assert verseBBB == lastPassageRef[0]
#                 verseC, verseV = verseCV.split( ':' )
#                 ourVerseRef = (verseC,verseV)
#                 assert ourVerseRef not in PARALLEL_VERSE_TABLE[verseBBB]

#                 assert ref1 and ref1.strip() == ref1
#                 BBB1, CV1 = ref1.split( '_' )
#                 assert BBB1 != lastPassageRef[0]
#                 C1, V1 = CV1.split( ':' )
#                 refs = [(BBB1,C1,V1)]
#                 if ref2:
#                     assert ref2.strip() == ref2
#                     BBB2, CV2 = ref2.split( '_' )
#                     assert BBB2 != lastPassageRef[0]
#                     C2, V2 = CV2.split( ':' )
#                     refs.append( (BBB2,C2,V2) )
#                     if ref3:
#                         assert ref3.strip() == ref3
#                         BBB3, CV3 = ref3.split( '_' )
#                         assert BBB3 != lastPassageRef[0]
#                         C3, V3 = CV3.split( ':' )
#                         refs.append( (BBB3,C3,V3) )
#                 else: assert not ref3
#                 PARALLEL_VERSE_TABLE[verseBBB][ourVerseRef] = refs
#                 numLinks += 1
#     # print( f"({len(PARALLEL_VERSE_TABLE)}) {PARALLEL_VERSE_TABLE=}" )

#     vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  loadSynopticVerseTable() loaded {numLinks:,} links for {len(PARALLEL_VERSE_TABLE)} books." )
#     return True
# # end of createParallelPassagePages.loadSynopticVerseTable


# class MissingBookError( Exception ): pass
# class UntranslatedVerseError( Exception ): pass

# def createSynopticSectionPassagePagesForBook( level:int, folder:Path, thisBible, BBB:str, BBBLinks:list[str], state:State ) -> bool:
#     """
#     Create a page for every Bible passage that has related verses in other synoptic gospels.
#     """
#     fnPrint( DEBUGGING_THIS_MODULE, f"createSynopticSectionPassagePagesForBook( {level}, {folder}, {thisBible.abbreviation}, {BBB}, {BBBLinks}, {state.BibleVersions} )" )
#     BBBFolder = folder.joinpath(f'{BBB}/')
#     BBBLevel = level + 1


#     vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  createSynopticSectionPassagePagesForBook {BBBLevel}, {BBBFolder}, {BBB} from {len(BBBLinks)} books, {len(state.BibleVersions)} versions…" )
#     try: os.makedirs( BBBFolder )
#     except FileExistsError: pass # they were already there

#     # We don't want the book link for this book to be a recursive link, so remove <a> marking
#     ourTidyBBB = getOETTidyBBB( BBB )
#     ourTidyBbb = getOETTidyBBB( BBB, titleCase=True )
#     adjBBBLinksHtml = makeBookNavListParagraph( BBBLinks, 'OET-RV', state ) \
#             .replace( f'''<a title="{bookName(BBB,'OET')}" href="../{BBB}/">{ourTidyBBB}</a>''', ourTidyBBB )
#     numBBBSections = len( thisBible[BBB]._SectionIndex )
#     navBookListParagraph = makeBookNavListParagraph( BBBLinks, f'Related {thisBible.abbreviation}', state ) \
#                                 .replace( 'href="', 'href="../' ) # Because we use BBB sub-folders

#     # numChapters = None
#     # referenceBible = state.preloadedBibles['OET-LV']
#     # numChapters = referenceBible.getNumChapters( BBB ) # Causes the book to be loaded if not already
#     # introLinks = [ '<a title="Go to synoptic intro page" href="Intro.htm#Top">Intro</a>' ]
#     # chapterLinksParagraph = f'''<p class="chLst" id="chLst">{EM_SPACE.join( introLinks + [f'<a title="Go to synoptic verse page" href="C{ps}V1.htm#Top">Ps{ps}</a>' for ps in range(1,numChapters+1)] )}</p><!--chLst-->''' \
#     #     if BBB=='PSA' else \
#     #         f'''<p class="chLst" id="chLst">{ourTidyBbb if ourTidyBbb!='Yac' else 'Yacob/(James)'} {' '.join( introLinks + [f'<a title="Go to synoptic verse page" href="C{chp}V1.htm#Top">C{chp}</a>' for chp in range(1,numChapters+1)] )}</p><!--chLst-->'''

#     # Now, make the actual pages
#     vPrint( 'Info', DEBUGGING_THIS_MODULE, f"    Creating synoptic section pages for {thisBible.abbreviation} {BBB}…" )
#     usedParallels = []
#     for n,startC,startV,endC,endV,sectionName,reasonName,contextList,verseEntryList,sFilename in state.sectionsListsForSections[thisBible.abbreviation][BBB]:
#         if endC == '?': # Then these are the OET-RV additional/alternative headings
#             assert thisBible.abbreviation == 'OET-RV'
#             assert endV == '?'
#             continue
#         documentLink = f'<a title="Whole document view" href="../byDoc/{BBB}.htm#Top">{ourTidyBBB}</a>'
#         startChapterLink = f'''<a title="Chapter view" href="../byC/{BBB}_{'Intro' if startC=='-1' else f'C{startC}'}.htm#Top">{'Intro' if startC=='-1' else startC}</a>'''
#         endChapterLink = f'''<a title="Chapter view" href="../byC/{BBB}_{'Intro' if endC=='-1' else f'C{endC}'}.htm#Top">{'Intro' if endC=='-1' else endC}</a>'''
#         leftLink = f'<a title="Previous section" href="{BBB}_S{n-1}.htm#Top">←</a> ' if n>0 else ''
#         rightLink = f' <a title="Next section" href="{BBB}_S{n+1}.htm#Top">→</a>' if n<numBBBSections-1 else ''
#         parallelLink = f''' <a title="Parallel verse view" href="{'../'*level}par/{BBB}/C{'1' if startC=='-1' else startC}V{startV}.htm#Top">║</a>'''
#         interlinearLink = f''' <a title="Interlinear verse view" href="{'../'*level}ilr/{BBB}/C{'1' if startC=='-1' else startC}V{startV}.htm#Top">═</a>''' if BBB in state.booksToLoad['OET'] else ''
#         detailsLink = f''' <a title="Show details about this work" href="{'../'*(level-1)}details.htm#Top">©</a>'''

#         synopticSectionHtml = f'''<h1><span title="{state.BibleNames[thisBible.abbreviation]}">{thisBible.abbreviation}</span> by synoptic section {ourTidyBBB} {'Intro' if startC=='-1' else startC}:{startV}</h1>
# <p class="secNav">{leftLink}{documentLink} {startChapterLink}:{startV}–{endChapterLink}:{endV}{rightLink}{parallelLink}{interlinearLink}{detailsLink}</p>
# {state.OET_UNFINISHED_WARNING_HTML_PARAGRAPH if 'OET' in thisBible.abbreviation else ''}
# <h1>{sectionName}</h1>
# '''
#         if isinstance( thisBible, ESFMBible.ESFMBible ): # e.g., OET-RV
#             verseEntryList = livenOETWordLinks( thisBible, BBB, verseEntryList, f"{'../'*BBBLevel}ref/{'GrkWrd' if NT else 'HebWrd'}/{{n}}.htm#Top", state )
#         textHtml = convertVerseEntryListToHtml( BBBLevel, thisBible.abbreviation, (BBB,startC), 'relatedPassage', contextList, verseEntryList, basicOnly=False, state=state )
#         # textHtml = livenIORs( BBB, textHtml, sections )
#         if thisBible.abbreviation == 'OET-RV':
#             textHtml = do_OET_RV_HTMLcustomisations( textHtml )
#         elif thisBible.abbreviation == 'OET-LV':
#             textHtml = do_OET_LV_HTMLcustomisations( f"ParallelPassage={BBB}_{C}:{V}", textHtml )
#         elif thisBible.abbreviation == 'LSV':
#             textHtml = do_LSV_HTMLcustomisations( textHtml )
#         elif thisBible.abbreviation == 'T4T':
#             textHtml = do_T4T_HTMLcustomisations( textHtml )
#         sectionHtmlList = [textHtml]
#         sectionHeadingsList = [ourTidyBbb]
#         sectionBBBList = [BBB]

#         # Ok, we do a first pass to count how many parallel versions there are (to get our number of columns)
#         intEndC, intEndV = int(endC), int(endV)
#         intC, intV = int(startC), int(startV)
#         synopticBBBSet = set()
#         for _safetyCount in range( 100 ):
#             strC, strV = str(intC), str(intV)
#             try:
#                 refs = PARALLEL_VERSE_TABLE[BBB][(strC,strV)]
#             except KeyError:
#                 refs = ()
#             for refBBB,_refC,_refV in refs:
#                 print( f"{BBB} {strC}:{strV} {refBBB} {_refC}:{_refV}")
#                 synopticBBBSet.add( refBBB )

#             intV += 1
#             try: numVerses = thisBible.getNumVerses( BBB, intC )
#             except KeyError:
#                 logging.critical( f"Can't get number of verses for {thisBible.abbreviation} {BBB} {intC}")
#                 assert False, "We want to stop here"
#                 continue
#             if intV > numVerses:
#                 intC += 1
#                 intV = 1
#             if intC>intEndC \
#             or (intC==intEndC and intV>intEndV):
#                 break # We've passed the end of our current section
#         else: # need to increase _safetyCount for long section
#             print( f"Need to increase _safetyCount {_safetyCount} for {thisBible.abbreviation} {BBB} {startC}:{startV} {endC}:{endV}")
#         dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"Got BBB set for {BBB} {strC}:{strV} ({len(synopticBBBSet)}) {synopticBBBSet=}")
#         if BBB == 'MAT':
#             if 'MRK' in synopticBBBSet: sectionBBBList.append( 'MRK' ); sectionHeadingsList.append( 'Mark' )
#             if 'LUK' in synopticBBBSet: sectionBBBList.append( 'LUK' ); sectionHeadingsList.append( 'Luke' )
#             if 'JHN' in synopticBBBSet: sectionBBBList.append( 'JHN' ); sectionHeadingsList.append( 'John' )
#         elif BBB == 'MRK':
#             if 'MAT' in synopticBBBSet: sectionBBBList.append( 'MAT' ); sectionHeadingsList.append( 'Matt.' )
#             if 'LUK' in synopticBBBSet: sectionBBBList.append( 'LUK' ); sectionHeadingsList.append( 'Luke' )
#             if 'JHN' in synopticBBBSet: sectionBBBList.append( 'JHN' ); sectionHeadingsList.append( 'John' )
#         elif BBB == 'LUK':
#             if 'MRK' in synopticBBBSet: sectionBBBList.append( 'MRK' ); sectionHeadingsList.append( 'Mark' )
#             if 'MAT' in synopticBBBSet: sectionBBBList.append( 'MAT' ); sectionHeadingsList.append( 'Matt.' )
#             if 'JHN' in synopticBBBSet: sectionBBBList.append( 'JHN' ); sectionHeadingsList.append( 'John' )
#         elif BBB == 'JHN':
#             if 'MRK' in synopticBBBSet: sectionBBBList.append( 'MRK' ); sectionHeadingsList.append( 'Mark' )
#             if 'MAT' in synopticBBBSet: sectionBBBList.append( 'MAT' ); sectionHeadingsList.append( 'Matt.' )
#             if 'LUK' in synopticBBBSet: sectionBBBList.append( 'LUK' ); sectionHeadingsList.append( 'Luke' )
#         else: unexpected_BBB
#         assert len(sectionHeadingsList) == len(synopticBBBSet) + 1
#         assert len(sectionBBBList) == len(sectionHeadingsList)
#         for j in range( len(sectionHeadingsList)-1 ): sectionHtmlList.append( '' )
#         assert len(sectionHtmlList) == len(sectionHeadingsList)
#         if len(sectionBBBList) > 1:
#             usedParallels.append( (startC,startV) )
#         elif ONLY_MAKE_PAGES_WHICH_HAVE_PARALLELS:
#             continue

#         # Ok, now we do the second pass to actually form the parallel verses
#         intEndC, intEndV = int(endC), int(endV)
#         intC, intV = int(startC), int(startV)
#         for _safetyCount in range( 100 ):
#             strC, strV = str(intC), str(intV)
#             try:
#                 refs = PARALLEL_VERSE_TABLE[BBB][(strC,strV)]
#             except KeyError:
#                 refs = ()
#             for refBBB,refC,refV in refs:
#                 print( f"{BBB} {strC}:{strV} {refBBB} {refC}:{refV}")
#                 assert refBBB != BBB
#                 verseEntryList, contextList = thisBible.getContextVerseData( (refBBB, refC) if refC=='-1' else (refBBB, refC, refV) )
#                 if isinstance( thisBible, ESFMBible.ESFMBible ):
#                     verseEntryList = livenOETWordLinks( thisBible, refBBB, verseEntryList, f"{'../'*BBBLevel}ref/{'GrkWrd' if NT else 'HebWrd'}/{{n}}.htm#Top", state )
#                 refHtml = convertVerseEntryListToHtml( BBBLevel, thisBible.abbreviation, (refBBB,refC,refV), 'verse', contextList, verseEntryList, basicOnly=(refC!='-1'), state=state )
#                 print( f"{BBB} {strC}:{strV} {refBBB} {refC}:{refV} {refHtml=}")
#                 BBBix = sectionBBBList.index( refBBB )
#                 sectionHtmlList[BBBix] = f'{sectionHtmlList[BBBix]}\n<span class="parCV">{refC}:{refV}</span> {refHtml}'

#             intV += 1
#             try: numVerses = thisBible.getNumVerses( BBB, intC )
#             except KeyError:
#                 logging.critical( f"Can't get number of verses for {thisBible.abbreviation} {BBB} {intC}")
#                 assert False, "We want to stop here"
#                 continue
#             if intV > numVerses:
#                 intC += 1
#                 intV = 1
#             if intC>intEndC \
#             or (intC==intEndC and intV>intEndV):
#                 break # We've passed the end of our current section
#         else: # need to increase _safetyCount for long section
#             print( f"Need to increase _safetyCount {_safetyCount} for {thisBible.abbreviation} {BBB} {startC}:{startV} {endC}:{endV}")

#         # Now we need to create the division containing all the columns
#         containerClassname = f'container{len(sectionHeadingsList)}'
#         synopticSectionHtml = f'''{synopticSectionHtml}<div class="{containerClassname}">'''
#         for bkNameAbbrev in sectionHeadingsList:
#             synopticSectionHtml = f'''{synopticSectionHtml}<h2>{bkNameAbbrev}</h2>'''
#         for htmlChunk in sectionHtmlList:
#             synopticSectionHtml = f'''{synopticSectionHtml}\n<div class="chunkRV">{htmlChunk}</div><!--chunkRV-->'''
#         synopticSectionHtml = f'''{synopticSectionHtml}\n</div><!--{containerClassname}-->'''

#         filepath = BBBFolder.joinpath( sFilename )
#         top = makeTop( BBBLevel, thisBible.abbreviation, 'relatedPassage', None, state ) \
#                 .replace( '__TITLE__', f"{thisBible.abbreviation} {ourTidyBBB} section{' TEST' if state.TEST_MODE_FLAG else ''}" ) \
#                 .replace( '__KEYWORDS__', f'Bible, {thisBible.abbreviation}, synoptic, parallel, {ourTidyBBB}' ) \
#                 .replace( f'''<a title="{state.BibleNames[thisBible.abbreviation]}" href="{'../'*2}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/rel/{sFilename}#Top">{thisBible.abbreviation}</a>''',
#                         f'''<a title="Up to {state.BibleNames[thisBible.abbreviation]}" href="{'../'*2}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/">↑{thisBible.abbreviation}</a>''' )
#         synopticSectionHtml = f'''{top}<!--synoptic section page-->
# {navBookListParagraph}
# {removeDuplicateCVids( BBB, synopticSectionHtml )}
# {makeBottom( BBBLevel, 'relatedPassage' )}'''
#         assert checkHtml( f'{thisBible.abbreviation}', synopticSectionHtml )
#         assert not filepath.is_file() # Check that we're not overwriting anything
#         with open( filepath, 'wt', encoding='utf-8' ) as sectionHtmlFile:
#             sectionHtmlFile.write( synopticSectionHtml )
#         vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(synopticSectionHtml):,} characters written to {filepath}" )

#     # Create index page for this book
#     # Now make the section index file for this book
#     filename1 = 'index.htm'
#     filepath1 = BBBFolder.joinpath( filename1 )
#     top = makeTop( BBBLevel, thisBible.abbreviation, 'relatedSectionIndex', None, state, (BBB,) ) \
#             .replace( '__TITLE__', f"{thisBible.abbreviation} {ourTidyBBB} sections{' TEST' if state.TEST_MODE_FLAG else ''}" ) \
#             .replace( '__KEYWORDS__', f'Bible, {thisBible.abbreviation}, related, parallel, sections, {ourTidyBBB}' ) \
#             .replace( f'''<a title="{state.BibleNames[thisBible.abbreviation]}" href="{'../'*2}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/rel/{filename1}#Top">{thisBible.abbreviation}</a>''',
#                     f'''<a title="Up to {state.BibleNames[thisBible.abbreviation]}" href="{'../'*2}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/">↑{thisBible.abbreviation}</a>''' )
#     synopticSectionIndexHtml = f'<h1 id="Top">Index of parallel sections for {thisBible.abbreviation} {ourTidyBBB}</h1>'
#     for _nnn,startC,startV,_endC,_endV,sectionName,reasonName,_contextList,_verseEntryList,sFilename in state.sectionsListsForSections[thisBible.abbreviation][BBB]:
#         if (startC,startV) not in usedParallels: continue # Only make the index for sections that we made pages for
#         reasonString = '' if reasonName=='Section heading' and not state.TEST_MODE_FLAG else f' ({reasonName})' # Suppress '(Section Heading)' appendages in the list
#         # NOTE: word 'Alternate ' is defined in the above OET function at start of main loop
#         synopticSectionIndexHtml = f'''{synopticSectionIndexHtml}<p class="{'alternateHeading' if reasonName.startswith('Alternate ') else 'sectionHeading'}"><a title="View section" href="{sFilename}#Top">{'Intro' if startC=='-1' else startC}:{startV} <b>{sectionName}</b>{reasonString}</a></p>'''
#         # sectionHtml = f'''{sectionHtml}<p class="sectionHeading"><a title="View section" href="{filename}#Top">{'Intro' if startC=='-1' else startC}:{startV} <b>{sectionName}</b>{reasonString}</a></p>'''
#     synopticSectionIndexHtml = f'''{top}<!--sections page-->
# {navBookListParagraph}
# {synopticSectionIndexHtml}
# {makeBottom( BBBLevel, 'relatedSectionIndex' )}'''
#     assert checkHtml( f'{thisBible.abbreviation}', synopticSectionIndexHtml )
#     assert not filepath1.is_file() # Check that we're not overwriting anything
#     with open( filepath1, 'wt', encoding='utf-8' ) as sectionHtmlFile:
#         sectionHtmlFile.write( synopticSectionIndexHtml )
#     vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(synopticSectionIndexHtml):,} characters written to {filepath1}" )

#     # Write a second copy of the index page up a level
#     filename2 = f'{BBB}.htm'
#     filepath2 = folder.joinpath( filename2 )
#     top = makeTop( level, thisBible.abbreviation, 'relatedSectionIndex', None, state, (BBB,) ) \
#             .replace( '__TITLE__', f"{thisBible.abbreviation} {ourTidyBBB} sections{' TEST' if state.TEST_MODE_FLAG else ''}" ) \
#             .replace( '__KEYWORDS__', f'Bible, {thisBible.abbreviation}, related, parallel, sections, {ourTidyBBB}' ) \
#             .replace( f'''<a title="{state.BibleNames[thisBible.abbreviation]}" href="{'../'*2}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/rel/{filename2}#Top">{thisBible.abbreviation}</a>''',
#                       f'''<a title="Up to {state.BibleNames[thisBible.abbreviation]}" href="{'../'*2}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/">↑{thisBible.abbreviation}</a>''' )
#     synopticSectionIndexHtml = f'<h1 id="Top">Index of parallel sections for {thisBible.abbreviation} {ourTidyBBB}</h1>'
#     for _nnn,startC,startV,_endC,_endV,sectionName,reasonName,_contextList,_verseEntryList,sFilename in state.sectionsListsForSections[thisBible.abbreviation][BBB]:
#         if (startC,startV) not in usedParallels: continue # Only make the index for sections that we made pages for
#         reasonString = '' if reasonName=='Section heading' and not state.TEST_MODE_FLAG else f' ({reasonName})' # Suppress '(Section Heading)' appendages in the list
#         # NOTE: word 'Alternate ' is defined in the above OET function at start of main loop
#         synopticSectionIndexHtml = f'''{synopticSectionIndexHtml}<p class="{'alternateHeading' if reasonName.startswith('Alternate ') else 'sectionHeading'}"><a title="View section" href="{BBB}/{sFilename}#Top">{'Intro' if startC=='-1' else startC}:{startV} <b>{sectionName}</b>{reasonString}</a></p>'''
#         # sectionHtml = f'''{sectionHtml}<p class="sectionHeading"><a title="View section" href="{filename}#Top">{'Intro' if startC=='-1' else startC}:{startV} <b>{sectionName}</b>{reasonString}</a></p>'''
#     synopticSectionIndexHtml = f'''{top}<!--sections page-->
# {navBookListParagraph}
# {synopticSectionIndexHtml}
# {makeBottom( level, 'relatedSectionIndex' )}'''
#     assert checkHtml( f'{thisBible.abbreviation}', synopticSectionIndexHtml )
#     assert not filepath2.is_file() # Check that we're not overwriting anything
#     with open( filepath2, 'wt', encoding='utf-8' ) as sectionHtmlFile:
#         sectionHtmlFile.write( synopticSectionIndexHtml )
#     vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(synopticSectionIndexHtml):,} characters written to {filepath2}" )

#     # vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  createSynopticSectionPassagePagesForBook() finished processing {len(vLinks):,} {BBB} verses." )
#     return True
# # end of createParallelPassagePages.createSynopticSectionPassagePagesForBook


def relatedLVPassage(level, reference, entries, state, chapterCache, column):
    """Keep the complete mapped LV counterpart optional within its RV column."""
    bible = state.preloadedBibles.get('OET-LV')
    if bible is None:return ''
    partialNote = ''
    if len(reference)>2 and re.fullmatch(r'\d+[a-z]+',str(reference[2])):
        # Section boundaries such as 16:4b do not repeat the verse marker.
        # Take its real marker from the RV verse so mapping includes this verse.
        wholeRef = (*reference[:2],re.match(r'\d+',str(reference[2]))[0])
        wholeEntries,_ = state.preloadedBibles['OET-RV'].getContextVerseData(wholeRef)
        marker = next((entry for entry in wholeEntries if entry.getMarker()=='v'),None)
        if marker is not None:
            entries = [marker,*entries]
            reference = wholeRef
            partialNote = '<p class="note">The RV section begins partway through a verse; the LV comparison includes that whole verse.</p>'
    html, native = renderOETLVPassage(level,bible,reference,entries,'relatedPassage',state,chapterCache,column)
    if not html:return ''
    html = _externaliseExcerptJumps(html,level,reference[0],'OET-LV',state)
    href = passageContextHref(level,native,'OET-LV',state) if native and native[1]!='-1' else None
    context = f'<p><a href="{href}">Read the Literal Version in context</a></p>' if href else ''
    return f'<details class="relatedLV"><summary>Show matching OET Literal Version passage</summary>{partialNote}{context}<div class="chunkLV">{html}</div></details>'


def addRelatedLVPassage(rvHtml, lvHtml):
    """Place the optional LV comparison after RV text, ahead of its notes."""
    if not lvHtml:return rvHtml
    separator = re.search(r'<hr class="line-before-(?:footnotes|xrefs)">',rvHtml)
    # Search only the RV markup: the LV disclosure retains its own notes inside.
    insertAt = separator.start() if separator else len(rvHtml)
    return f'{rvHtml[:insertAt]}{lvHtml}{rvHtml[insertAt:]}'


def relatedRVHtml(html, level, BBB, state, prefix, *, primary=False):
    """Isolate notes without changing destinations in other related pages."""
    html = _namespaceIds(html,prefix)
    if primary:
        # Other related pages address the primary RV column by V / CV anchors.
        html = re.sub(r'(id="|href="#)'+re.escape(prefix)+r'((?:C\d+)?V\d+[a-z]*)"',r'\1\2"',html)
    html = _externaliseExcerptJumps(html,level,BBB,'OET-RV',state)
    def wholeVerseContext(match):
        book,C,V = match.groups()
        href = passageContextHref(level,(book,C,V),'OET',state)
        return f'href="{href}"' if href else 'href="#Top"'
    html = re.sub(r'href="[^"]*/OET/bySec/([A-Z0-9]{3})_S\d+\.htm#C(\d+)V(\d+)[a-z]+"',wholeVerseContext,html)
    # Some source cross-references have a chapter-only origin (e.g. "5:").
    # Keep their label rather than linking to an absent verse-number anchor.
    return re.sub(r'<a\b[^>]*href="#(?:'+re.escape(prefix)+r')?C\d+V"[^>]*>(.*?)</a>',r'\1',html)


def createSectionCrossReferencePagesForBook( level:int, folder:Path, thisBible, BBB:str, BBBLinks:list[str], state:State ) -> bool:
    """
    Create a page for every Bible section and display section cross-references if they exist.

    Also, display verse cross-references at the bottom.
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"createSectionCrossReferencePagesForBook( {level}, {folder}, {thisBible.abbreviation}, {BBB}, {BBBLinks}, {state.BibleVersions} )" )
    assert thisBible.abbreviation == 'OET-RV'

    BBBFolder = folder.joinpath(f'{BBB}/')
    BBBLevel = level + 1
    NT = bos_books_codes_py.is_new_testament_nr( BBB )


    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 3:
        vPrint( 'Info', DEBUGGING_THIS_MODULE, f"  createSectionCrossReferencePagesForBook {BBBLevel}, {BBBFolder}, {BBB} from {len(BBBLinks)} books, {len(state.BibleVersions)} versions…" )
    try: os.makedirs( BBBFolder )
    except FileExistsError: pass # they were already there

    # We don't want the book link for this book to be a recursive link, so remove <a> marking
    ourTidyBBB = getOETTidyBBB( BBB )
    ourTidyBBBwithNotes = getOETTidyBBB( BBB, addNotes=True )
    ourTidyBbb = getOETTidyBBB( BBB, titleCase=True )
    ourTidyBbbWithNotes = getOETTidyBBB( BBB, titleCase=True, addNotes=True )
    adjBBBLinksHtml = makeBookNavListParagraph( BBBLinks, 'OET-RV', state ) \
            .replace( f'''<a title="{bookName(BBB,'OET')}" href="../{BBB}/">{ourTidyBBB}</a>''', ourTidyBBB )
    numBBBSections = len( thisBible[BBB]._SectionIndex )
    navBookListParagraph = makeBookNavListParagraph( BBBLinks, f'Related {thisBible.abbreviation}', state ) \
                                .replace( 'href="', 'href="../' ) # Because we use BBB sub-folders

    # First make a list of sections that we wish to display
    if ONLY_MAKE_PAGES_WHICH_HAVE_PARALLELS:
        availableSections = []
        for n,startC,startV,endC,endV,sectionName,reasonName,contextList,verseEntryList,sFilename in state.sectionsListsForSections[thisBible.abbreviation][BBB]:
            if endC == '?': # Then these are the OET-RV additional/alternative headings
                assert thisBible.abbreviation == 'OET-RV'
                assert endV == '?'
                continue
            if BBB in ('MAT','MRK','LUK','JHN') and startC=='-1': # Headers/Intro -- we always add parallels for these
                availableSections.append( (n,startC,startV,endC,endV,sectionName,reasonName,contextList,verseEntryList,sFilename) )
            else:
                for entry in verseEntryList:
                    if entry.getMarker() == 'r':
                        availableSections.append( (n,startC,startV,endC,endV,sectionName,reasonName,contextList,verseEntryList,sFilename) )
                        break
    else: # make a page for every section
        availableSections = state.sectionsListsForSections[thisBible.abbreviation][BBB]

    # Now, make the actual pages
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 3:
        vPrint( 'Info', DEBUGGING_THIS_MODULE, f"    Creating section cross-reference pages for {thisBible.abbreviation} {BBB}…" )
    sectionIndexLink = '<a title="Go up to OET-RV related-section index" href="index.htm#Top">⌂</a> '
    detailsLink = f''' <a title="Show details about this work" href="{'../'*(BBBLevel)}OET-RV/details.htm#Top">©</a>'''
    usedParallels = []
    for n,startC,startV,endC,endV,sectionName,reasonName,contextList,verseEntryList,sFilename in availableSections:
        # dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"     createSectionCrossReferencePagesForBook makeLoop{n} {startC}:{startV}-{endC}:{endV} '{sectionName}' {reasonName} {len(contextList)} {len(verseEntryList)} '{sFilename}'" )
        if endC == '?': # Then these are the OET-RV additional/alternative headings
            assert thisBible.abbreviation == 'OET-RV'
            assert endV == '?'
            continue
        assert startC is not None and endC is not None, f"{n} start={startC}:{startV} end={endC}:{endV}"

        # Get the section references from this original section
        #   and at the same time, collect all of the cross-references
        sectionReferences, collectedVerseCrossReferences = [], []
        if BBB in ('JHN','MRK','MAT','LUK') and startC=='-1': # Headers/Intro -- we always add parallels for these
            assert endC == '-1' # also
            for srBBB in ('JHN','MRK','MAT','LUK'):
                if srBBB != BBB:
                    sectionReferences.append( f'{srBBB} {startC}:{startV}-{endV}' )
        for entry in verseEntryList:
            if entry.getMarker() == 'r':
                rText = entry.getCleanText()
                # print( f"createSectionCrossReferencePagesForBook {BBB} {startC}:{startV}-{endC}:{endV} {rText=}")
                if rText[0]=='(' and rText[-1]==')': rText = rText[1:-1]
                # if rText == '1 Chr. 13:1-14; 15:25–16:6, 43': rText = '1 Chr. 13:1-14; 15:25–16:43' # From OET-RV SA2_6:1
                # elif rText == '2 Chr. 34:3-7, 29-33': rText = '2 Chr. 34:3-33' # From OET-RV KI2_19:20
                # elif rText == '2 Kgs 18:13-37; 19:14-19, 35-37; Isa 36:1-22; 37:8-38': rText = '2 Kgs 18:13–19:37; Isa 36:1–37:38' # From OET-RV CH2_32:1
                bits = rText.replace( ', ', '; ' ).split( '; ' )
                # NOTE: We now allow section references to be with s2 fields, i.e., not necessarily only at the beginning of our (s1-based) sections
                # assert not sectionReferences, f"Section references should only be at the section beginning {thisBible.abbreviation} {BBB} {rText=} {sectionReferences=}"
                sectionReferences += bits
            else: # not an 'r' marker, so look for cross-references
                oText = entry.getOriginalText()
                if oText and '\\x ' in oText: # then extract a list of verse cross-references
                    startIndex = 0
                    for _safetyCount in range( 9 ): # 6 wasn't enough
                        try: xStartIx = oText.index( '\\x ', startIndex )
                        except ValueError: break
                        xtIx = oText.index( '\\xt ', xStartIx+6 )
                        xEndIx = oText.index( '\\x*', xtIx+6 )
                        xrefGuts = oText[xtIx+4:xEndIx]
                        if xrefGuts not in collectedVerseCrossReferences: # don't have exact duplicates
                            collectedVerseCrossReferences.append( xrefGuts )
                        startIndex = xEndIx + 3
                    else: need_to_increase_xref_safety_count
        assert sectionReferences or not ONLY_MAKE_PAGES_WHICH_HAVE_PARALLELS
        crossReferencesBBBList, crossReferencesCVList = [], []
        hadXrefException = False
        for sr,sectionReference in enumerate( sectionReferences ):
            bits = sectionReference.split( ' ' )
            bookAbbreviation, cvPart = (bits[0],bits[1:]) if len(bits[0])>1 else (f'{bits[0]} {bits[1]}', bits[2:])
            xrefBBB = getBBBFromOETBookName( bookAbbreviation, f"createSectionCrossReferencePagesForBook( {thisBible.abbreviation}, {BBB}, {BBBLinks}, {state.BibleVersions} ) {sectionReference=}" )
            if xrefBBB is None and bookAbbreviation[0].isdigit() and (':' in bookAbbreviation or '-' in bookAbbreviation): # or bookAbbreviation.isdigit() might need to be added
                # It must be another reference in the same book
                xrefBBB = crossReferencesBBBList[-1]
                assert not cvPart
                cvPart = [sectionReference]
                sectionReferences[sr] = f'{xrefBBB} {sectionReference}'
            if xrefBBB:
                crossReferencesBBBList.append( xrefBBB )
                assert isinstance( cvPart, list ) and len(cvPart)==1 and isinstance( cvPart[0], str ), f"{sr} {BBB} {startC}:{startV} {sectionReference=} {cvPart=} from {sectionReferences=}"
                crossReferencesCVList.append( cvPart[0] )
            else:
                logging.warning( f"{sr} {BBB} {startC}:{startV} {sectionReferences=} got {sectionReference=} {bookAbbreviation=}" )
                hadXrefException = True
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 4:
            dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"      Got BBB set for {BBB} {startC}:{startV} {sectionReferences=} {crossReferencesBBBList=} {crossReferencesCVList=}" )
        assert len(crossReferencesBBBList) == len(crossReferencesCVList) == len(sectionReferences) or hadXrefException
        crossReferencesBBBSet = set( crossReferencesBBBList ) # Some books might appear more than once
        # assert BBB not in crossReferencesBBBSet # Not necessarily true
        usedParallels.append( (startC,startV) )

        documentAnchor = 'Top' if startC=='-1' else f'C{startC}V{re.match(r"\d+",startV)[0]}'
        documentLink = f'''<a title="Whole document view" href="{'../'*(BBBLevel)}OET/byDoc/{BBB}.htm#{documentAnchor}">{ourTidyBBBwithNotes}</a>'''
        startChapterLink = f'''<a title="Chapter view" href="{'../'*BBBLevel}OET/byC/{BBB}_{'Intro' if startC=='-1' else f'C{startC}'}.htm#Top">{'Intro' if startC=='-1' else startC}</a>'''
        endChapterLink = f'''<a title="Chapter view" href="{'../'*BBBLevel}OET/byC/{BBB}_{'Intro' if endC=='-1' else f'C{endC}'}.htm#Top">{'Intro' if endC=='-1' else endC}</a>'''
        leftLink = f'<a title="Previous section" href="{BBB}_S{n-1}.htm#Top">←</a> ' if n>0 else ''
        rightLink = f' <a title="Next section" href="{BBB}_S{n+1}.htm#Top">→</a>' if n<numBBBSections-1 else ''
        navRef = (BBB,'1','1') if startC=='-1' else (BBB,startC,startV)
        parallelLink = ' '+scriptureLink(BBBLevel,navRef,'OET-RV','OET','par','║',state,title='Parallel verse view')
        interlinearLink = ' '+scriptureLink(BBBLevel,navRef,'OET-RV','OET','ilr','═',state,title='Interlinear verse view') if BBB in state.booksToLoad['OET'] else ''

        crossReferencedSectionHtml = f'''<h1 id="Top"><span title="{state.BibleNames[thisBible.abbreviation]}">{thisBible.abbreviation}</span> by cross-referenced section {ourTidyBBBwithNotes} {'Intro' if startC=='-1' else startC}:{startV}</h1>
<p class="secNav">{sectionIndexLink}{leftLink}{documentLink} {startChapterLink}:{startV}–{endChapterLink}:{endV}{rightLink}{parallelLink}{interlinearLink}{detailsLink}</p>
{f'{state.JAMES_NAME_NOTE_HTML_PARAGRAPH}{NEWLINE}' if BBB=='JAM' else ''}<p class="rem">The OET Readers’ Version is designed to be read alongside the Literal Version. Expand the matching Literal Version beneath each passage. {state.OET_UNFINISHED_WARNING_HTML_TEXT}</p>
<h1>{'TEST ' if state.TEST_MODE_FLAG else ''}{sectionName}</h1>'''
        assert '\n\n' not in crossReferencedSectionHtml
        textHtml = convertVerseEntryListToHtml( BBBLevel, thisBible.abbreviation, (BBB,startC), 'relatedPassage', contextList, verseEntryList, basicOnly=False, state=state, livenWordLinks=isinstance( thisBible, ESFMBible.ESFMBible ), colouriseWordClasses=False, addNoLinkYetSpans=False )
        # textHtml = livenIORs( BBB, textHtml, sections )
        textHtml = do_OET_RV_HTMLcustomisations( f'ParallelPassageA={BBB}_{startC}', textHtml )

        sectionHeadingsList = [(ourTidyBbb,startC,f'{ourTidyBbbWithNotes} {startC}:{startV}{f"–{endV}" if endC==startC else f"—{endC}:{endV}"}')] # We use en-dash and em-dash onscreen
        lvChapterCache = {}
        sectionLVList = [relatedLVPassage(BBBLevel,(BBB,startC,startV),verseEntryList,state,lvChapterCache,0)]
        sectionBooks = [BBB]
        sectionHtmlList = [textHtml]
        # sectionBBBList = [BBB]

        # Ok, now actually form the parallel sections
        nextXrFnLetter = 'b'
        for srBBB,srCVpart in zip( crossReferencesBBBList, crossReferencesCVList, strict=True ):
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 4:
                dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"Parallel sections loop for {BBB} {startC}:{startV} -> {srBBB=} {srCVpart=}")
            if srBBB not in thisBible: # don't force that book to be loaded
                continue

            srTidyBbb = getOETTidyBBB( srBBB, titleCase=True, allowFourChars=True )
            srTidyBbbWithNotes = getOETTidyBBB( srBBB, titleCase=True, allowFourChars=True, addNotes=True )

            # TODO: Most of this next block of code should really be in BibleOrgSys
            if srCVpart.count(':')==1 and srCVpart.count(',')==1 and srCVpart.count('-')==2:
                srStartV, srEndV = srCVpart.split( ',' )
                assert srStartV.count(':')==1 and srStartV.count('-')==1 and srEndV.count('-')==1
                part1a, part1b = srStartV.split( '-' )
                part2a, part2b = srEndV.split( '-' )
                srCVpart = f'{part1a}-{part2b}'
            # if srCVpart == '18:13-14,19-24': srCVpart = '18:13-24' # from Mark 14:53
            # if srCVpart == '22:54-55,63-71': srCVpart = '22:54-71' # from Mark 14:53
            # if srCVpart == '18:15-18,25-27': srCVpart = '18:15-27' # from Mark 14:66
            # if srCVpart == '27:1-2,11-14': srCVpart = '27:1-14' # from Mark 15:1
            if ',' in srCVpart:
                if '-' in srCVpart: # comma plus hyphen: expect a verse range
                    srStartV, srEndV = srCVpart.split( '-' )
                    if ',' in srStartV:
                        assert srEndV.isdigit()
                        srStartC, part1b = srStartV.split( ':' )
                        assert srStartC.isdigit()
                        srEndC = srStartC
                        srStartV, _srStartV2 = part1b.split( ',' )
                        assert srStartV.isdigit() and _srStartV2.isdigit()
                        verseEntryList, contextList = thisBible.getContextVerseDataRange( (srBBB,srStartC,srStartV), (srBBB,srEndC,srEndV) )
                    elif ':' in srStartV and ':' not in srEndV:
                        srStartC, srStartV = srStartV.split( ':' )
                        assert srStartC.isdigit() and srStartV.isdigit()
                        part2Parts = srEndV.split( ',' )
                        srEndC, srEndV = srStartC, part2Parts[-1]
                        verseEntryList, contextList = thisBible.getContextVerseDataRange( (srBBB,srStartC,srStartV), (srBBB,srEndC,srEndV) )
                    else: noColon1a
                elif '–' in srCVpart: # comma plus en-dash: expect a chapter range
                    part1, part2 = srCVpart.split( '–' )
                    assert ',' not in part1
                    if ':' in part1:
                        srStartC, srStartV = part1.split( ':' )
                        assert srStartC.isdigit() and srStartV.isdigit()
                    else: noColon2a
                    if ':' in part2:
                        srEndC, part2b = part2.split( ':' )
                        assert srEndC.isdigit()
                        assert ',' in part2b
                        _part2b1, srEndV = part2b.split( ',' ) # We cheated a bit here, and just took the greater range instead of adding verses
                        assert srEndV.isdigit()
                        verseEntryList, contextList = thisBible.getContextVerseDataRange( (srBBB,srStartC,srStartV), (srBBB,srEndC,srEndV) )
                    else: noColon2b
                else: # comma but no hyphen: expect a verse list of two or more verses
                    if ':' in srCVpart:
                        srStartC, srVpart = srCVpart.split( ':' )
                        assert srStartC.isdigit()
                        srEndC = srStartC
                        srVs = srVpart.split( ',' )
                        verseEntryList, contextList = InternalBibleEntryList(), None
                        srStartV = None
                        for srV in srVpart.split( ',' ):
                            assert srV.isdigit()
                            if not srStartV: srStartV = srV # Remember the first one
                            srEndV = srV # and the last one
                            thisVerseEntryList, thisContextList = thisBible.getContextVerseData( (srBBB,srStartC) if srStartC=='-1' else (srBBB,srStartC,srV) )
                            verseEntryList += thisVerseEntryList
                            if contextList is None: contextList = thisContextList # Keep the first one
                    else: noColon3a
            else: # no commas
                if '-' in srCVpart: # no commas, hyphen: expect a verse range (but chapter number could be '-1')
                    if srCVpart.startswith( '-1:'):
                        assert srCVpart.count( '-' ) == 2
                        srStartV, srEndV = srCVpart.rsplit( '-', 1 )
                        # print( f"{srCVpart=} {srStartV=} {srEndV=}"); assert False, "We want to stop here"
                    else: srStartV, srEndV = srCVpart.split( '-' )
                    if ':' not in srCVpart: # it must just be two verse numbers
                        assert srStartC.isdigit() # From previous loop
                        srEndC = srStartC
                        assert srStartV.isdigit() and srEndV.isdigit()
                        verseEntryList, contextList = thisBible.getContextVerseDataRange( (srBBB,srStartC,srStartV), (srBBB,srEndC,srEndV) )
                    elif ':' in srStartV and ':' not in srEndV:
                        srStartC, srStartV = srStartV.split( ':' )
                        assert srStartC.isdigit() or srStartC == '-1'
                        srStartV = str( getSmallLeadingInt( srStartV ) )
                        srEndC, srEndV = srStartC, str( getSmallLeadingInt( srEndV ) )
                        assert srStartV.isdigit() and srEndV.isdigit()
                        try:
                            verseEntryList, contextList = thisBible.getContextVerseDataRange( (srBBB,srStartC,srStartV), (srBBB,srEndC,srEndV), strict=False )
                        except KeyError:
                            logging.critical( f"createSectionCrossReferencePagesForBook {BBB} {startC}:{startV} was unable to find {srBBB} {srStartC}:{srStartV}" )
                            assert False, "We want to stop here"
                    elif ':' in srStartV and ':' in srEndV:
                        logging.critical( f"Expected en-dash (not hyphen) in {BBB} {startC}:{startV} section cross-reference {srBBB} {srCVpart}" )
                        assert False, "We want to stop here"
                        srStartC, srStartV = srStartV.split( ':' )
                        srStartV = str( getSmallLeadingInt( srStartV ) )
                        srEndC, srEndV = srEndV.split( ':' )
                        srEndV = str( getSmallLeadingInt( srEndV ) )
                        assert srStartC.isdigit() and srStartV.isdigit() and srEndC.isdigit() and srEndV.isdigit()
                        verseEntryList, contextList = thisBible.getContextVerseDataRange( (srBBB,srStartC,srStartV), (srBBB,srEndC,srEndV), strict=False )
                    else: noColon1b
                elif '–' in srCVpart: # no commas, but have en-dash: expect a chapter range
                    srStartV, srEndV = srCVpart.split( '–' )
                    if ':' in srStartV and ':' in srEndV:
                        srStartC, srStartV = srStartV.split( ':' )
                        srEndC, srEndV = srEndV.split( ':' )
                        assert srStartC.isdigit() and srStartV.isdigit()
                        assert srEndC.isdigit() and srEndV.isdigit()
                        verseEntryList, contextList = thisBible.getContextVerseDataRange( (srBBB,srStartC,srStartV), (srBBB,srEndC,srEndV) )
                    else: noColon2b
                else: # no hyphen or en-dash
                    if ':' in srCVpart:
                        srStartC, srVpart = srCVpart.split( ':' )
                        assert srStartC.isdigit()
                        srStartV = str( getSmallLeadingInt(srVpart) )
                        srEndC, srEndV = srStartC, srStartV
                        verseEntryList, contextList = thisBible.getContextVerseData( (srBBB,srStartC) if srStartC=='-1' else (srBBB,srStartC,srStartV) )
                    else: # no colon -- must be a whole chapter
                        srStartC, srStartV = srCVpart, '1'
                        assert srStartC.isdigit() and srStartV.isdigit()
                        srEndC = srStartC
                        verseEntryList, contextList = thisBible.getContextVerseData( (srBBB,srStartC) )
                        srEndV = str( thisBible.getNumVerses( srBBB, srStartC ) )
            # lastV = None
            for entry in verseEntryList:
                oText = entry.getOriginalText()
                # if entry.getMarker() == 'v':
                #     print( f"createSectionCrossReferencePagesForBook {oText=}")
                #     assert oText != lastV
                #     lastV = oText
                if oText and '\\x ' in oText: # then extract a list of verse cross-references
                    startIndex = 0
                    for _safetyCount2 in range( 6 ): # 5 wasn't enough for MRK
                        try: xStartIx = oText.index( '\\x ', startIndex )
                        except ValueError: break
                        xtIx = oText.index( '\\xt ', xStartIx+6 )
                        xEndIx = oText.index( '\\x*', xtIx+6 )
                        thisXref = oText[xtIx+4:xEndIx]
                        if thisXref not in collectedVerseCrossReferences: # already
                            collectedVerseCrossReferences.append( thisXref ) # Only save the guts of the xref
                        startIndex = xEndIx + 3
                    else: need_to_increase_safety_count2
            sectionHeadingsList.append( (srTidyBbb,srStartC,f'{srTidyBbbWithNotes} {srStartC}:{srStartV}{f"–{srEndV}" if srEndC==srStartC else f"—{srEndC}:{srEndV}"}') ) # We use en-dash and em-dash onscreen

            textHtml = convertVerseEntryListToHtml( BBBLevel, thisBible.abbreviation, (srBBB,srStartC), 'relatedPassage', contextList, verseEntryList, basicOnly=False, state=state, livenWordLinks=isinstance( thisBible, ESFMBible.ESFMBible ), colouriseWordClasses=False, addNoLinkYetSpans=False )
            # textHtml = livenIORs( BBB, textHtml, sections )
            textHtml = do_OET_RV_HTMLcustomisations( f'ParallelPassageB={srBBB}_{srStartC}', textHtml )
            sectionHtmlList.append( textHtml )
            sectionLVList.append(relatedLVPassage(BBBLevel,(srBBB,srStartC,srStartV),verseEntryList,state,lvChapterCache,len(sectionLVList)))
            sectionBooks.append(srBBB)

        # Now we need to create the division containing all the columns
        assert len(sectionHeadingsList) <= 5, f"{BBB} {startC}:{startV} section cross-reference {len(sectionHeadingsList)} {sectionHeadingsList}" # Otherwise we need to add another one to the CSS
        containerClassname = f'container{len(sectionHeadingsList)}'
        crossReferencedSectionHtml = f'''{crossReferencedSectionHtml}<div class="{containerClassname} relatedPassages">'''
        for hh,htmlChunk in enumerate( sectionHtmlList ):
            bkNameAbbrev,headingC,preformedString = sectionHeadingsList[hh]
            preformedString = preformedString.replace(' -1:',' Intro:')
            if hh==0: # First/original section
                preformedString = f'<a href="../../OET/bySec/{sFilename}#Top">{preformedString}</a>' # Make it a live link to the OET section (without related sections)
            # Adjust the xref and footnote numbers so we don't have duplicate ids on the page
            replacementLetter = chr( ord('a') + hh ) # abcde
            assert replacementLetter in 'abcde'
            htmlChunk = relatedRVHtml(htmlChunk,BBBLevel,sectionBooks[hh],state,replacementLetter,primary=hh==0)
            htmlChunk = addRelatedLVPassage(htmlChunk,sectionLVList[hh])
            assert checkHtml( f'crossReferencedSection-{hh}', htmlChunk, segmentOnly=True )
            crossReferencedSectionHtml = f'''{crossReferencedSectionHtml}\n<div class="relatedPassageColumn"><h3>{preformedString}</h3><div class="chunkRV">{htmlChunk}</div><!--chunkRV--></div>'''
        crossReferencedSectionHtml = f'''{crossReferencedSectionHtml}\n</div><!--{containerClassname}-->'''
        assert '\n\n' not in crossReferencedSectionHtml
        assert 'None.htm' not in crossReferencedSectionHtml, crossReferencedSectionHtml
        assert '.htm#aC' not in crossReferencedSectionHtml and '.htm#bC' not in crossReferencedSectionHtml, crossReferencedSectionHtml
        assert '.htm#aV' not in crossReferencedSectionHtml and '.htm#bV' not in crossReferencedSectionHtml, crossReferencedSectionHtml

        # Now list all the combined cross-references with their passages
        xrefHtml = ''
        if collectedVerseCrossReferences:
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 3:
                dPrint( 'Info', DEBUGGING_THIS_MODULE, f"      {BBB} {startC}:{startV} collectedVerseCrossReferences = ({len(collectedVerseCrossReferences)}) {collectedVerseCrossReferences}" )
            splitUpCollectedVerseCrossReferences = []
            for collectedVerseCrossReference in collectedVerseCrossReferences:
                if not splitUpCollectedVerseCrossReferences \
                and not (collectedVerseCrossReference[1]==' ' and collectedVerseCrossReference[0] in '123'):
                    # This is the first crossReference but doesn't start with something like '3 Jn'
                    firstPart = collectedVerseCrossReference.split( ' ')[0]
                    attemptedBBB = getBBBFromOETBookName( firstPart, f"createSectionCrossReferencePagesForBook( {thisBible.abbreviation}, {BBB}, {BBBLinks}, {state.BibleVersions} ) {collectedVerseCrossReference=}" )
                    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 4:
                        dPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {collectedVerseCrossReference=} {firstPart=} {attemptedBBB=}" )
                    # if attemptedBBB is None and thisBible.abbreviation=='OET-RV' and firstPart[0]=='Y':
                    #     # Maybe we need to convert something like Yoel to Joel
                    #     attemptedBBB = bos_books_codes_py.english_name_to_bos_book_code( f'J{firstPart[1:]}' )
                    if attemptedBBB is None:
                        # If might be an internal reference to this same book
                        #   so prepend this book code
                        collectedVerseCrossReference = f'{BBB} {collectedVerseCrossReference}'
                try:
                    splitUpCollectedVerseCrossReferences += collectedVerseCrossReference.split( '; ' )
                except ValueError: # No semicolon
                    splitUpCollectedVerseCrossReferences.append( collectedVerseCrossReference )
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 3:
                dPrint( 'Info', DEBUGGING_THIS_MODULE, f"      ({len(splitUpCollectedVerseCrossReferences)}) {splitUpCollectedVerseCrossReferences=}" )
            doneCrossReferences = []
            lastXrefBBB = lastXrefC = None
            # Seems that the max is 71
            for ccc, collectedVerseCrossReference in enumerate( splitUpCollectedVerseCrossReferences ):
                # print( f"{ccc=}/{len(splitUpCollectedVerseCrossReferences)}" )
                if ccc < 20:
                    replacementLetter = chr( ord('g') + ccc ) # ghijk...
                    assert replacementLetter in 'ghijklmnopqrstuvwxyz', f"{ccc=} {replacementLetter=}"
                elif ccc < 46:
                    replacementLetter = f"a{chr( ord('a') + ccc - 20 ) }"
                    assert replacementLetter[1] in 'abcdefghijklmnopqrstuvwxyz', f"{ccc=} {replacementLetter=}"
                else:
                    replacementLetter = f"b{chr( ord('a') + ccc - 46 ) }"
                    assert replacementLetter[1] in 'abcdefghijklmnopqrstuvwxy', f"{ccc=} {replacementLetter=}"
                # print( f"  {ccc=} {replacementLetter=}" )
                if collectedVerseCrossReference not in doneCrossReferences:
                    if collectedVerseCrossReference[1]==' ' and collectedVerseCrossReference[0] in 'abcdef':
                        collectedVerseCrossReference = collectedVerseCrossReference[2:]
                    elif collectedVerseCrossReference.startswith('\\xo ') and collectedVerseCrossReference[4] in 'abcdef' and collectedVerseCrossReference[5:].startswith(' \\xt '):
                        collectedVerseCrossReference = collectedVerseCrossReference[10:]
                    if collectedVerseCrossReference[-1] == '.':
                        collectedVerseCrossReference = collectedVerseCrossReference[:-1]
                    assert '\\' not in collectedVerseCrossReference, f"{BBB} {startC}:{startV} got {collectedVerseCrossReference=}"
                    lastXrefBBB, lastXrefC, verseEntryList, contextList = getVerseDataListForReference( collectedVerseCrossReference, thisBible, lastXrefBBB, lastXrefC )
                    # lastXrefNT = bos_books_codes_py.is_new_testament_nr( lastXrefBBB )
                    textHtml = ''
                    if verseEntryList:
                        textHtml = convertVerseEntryListToHtml( BBBLevel, thisBible.abbreviation, (lastXrefBBB,lastXrefC), 'relatedPassage', contextList, verseEntryList, basicOnly=False, state=state, livenWordLinks=isinstance( thisBible, ESFMBible.ESFMBible ), colouriseWordClasses=False, addNoLinkYetSpans=False )
                        # NOTE: textHtml can be empty here
                        # textHtml = livenIORs( BBB, textHtml, sections )
                        if thisBible.abbreviation == 'OET-RV':
                            textHtml = do_OET_RV_HTMLcustomisations( f'ParallelPassageX={lastXrefBBB}_{lastXrefC}', textHtml )
                        elif thisBible.abbreviation == 'OET-LV':
                            textHtml = do_OET_LV_HTMLcustomisations( f'ParallelPassageX={lastXrefBBB}_{lastXrefC}', textHtml )
                        elif thisBible.abbreviation == 'LSV':
                            textHtml = do_LSV_HTMLcustomisations( f'ParallelPassageX={lastXrefBBB}_{lastXrefC}', textHtml )
                        elif thisBible.abbreviation == 'T4T':
                            textHtml = do_T4T_HTMLcustomisations( f'ParallelPassageX={lastXrefBBB}_{lastXrefC}', textHtml )
                    thisXrefHtml = relatedRVHtml(f'''<p><b>{collectedVerseCrossReference}</b>:</p>{textHtml if textHtml else 'Sorry, unable to find data for this passage.'}''',BBBLevel,lastXrefBBB,state,replacementLetter)
                    if verseEntryList:
                        thisXrefHtml = addRelatedLVPassage(thisXrefHtml,relatedLVPassage(BBBLevel,(lastXrefBBB,lastXrefC),verseEntryList,state,lvChapterCache,f'x{ccc}'))
                    assert '.htm#aC' not in thisXrefHtml and '.htm#bC' not in thisXrefHtml, thisXrefHtml
                    assert '.htm#aV' not in thisXrefHtml and '.htm#bV' not in thisXrefHtml, thisXrefHtml
                    assert '.htm#gC' not in thisXrefHtml and '.htm#hC' not in thisXrefHtml, thisXrefHtml
                    # print( f"{thisXrefHtml=}" )
                    # if 'Fn' in thisXrefHtml or 'Xr' in thisXrefHtml: assert False, "We want to stop here"
                    xrefHtml = f"{xrefHtml}{NEWLINE if xrefHtml else ''}{thisXrefHtml}"
                    doneCrossReferences.append( collectedVerseCrossReference )
            assert '.htm#aC' not in xrefHtml and '.htm#bC' not in xrefHtml, xrefHtml
            assert '.htm#aV' not in xrefHtml and '.htm#bV' not in xrefHtml, xrefHtml
            assert '.htm#gC' not in xrefHtml and '.htm#hC' not in xrefHtml, xrefHtml
            xrefHtml = f'<div><h2>Collected OET-RV cross-references</h2>\n{xrefHtml}\n</div><!--end of collectedCrossReferences-->'

        # Add the UBS parallel passages and OT quotations for this section
        if ubsParallelsHtml := ubsSectionParallelsHtml( BBBLevel, BBB, startC, startV, endC, endV, state ):
            xrefHtml = f"{xrefHtml}{NEWLINE if xrefHtml else ''}{ubsParallelsHtml}"

        filepath = BBBFolder.joinpath( sFilename )
        top = makeTop(BBBLevel, thisBible.abbreviation, 'relatedPassage', None, state, (BBB,startC,startV),
                metadata=sectionMetadata(thisBible.abbreviation, BBB, startC, startV, endC, endV, sectionName, related=True)) \
                .replace( f'''<a title="{state.BibleNames[thisBible.abbreviation]}" href="{'../'*2}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/rel/{sFilename}#Top">{thisBible.abbreviation}</a>''',
                        f'''<a title="Up to {state.BibleNames[thisBible.abbreviation]}" href="{'../'*2}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/">↑{thisBible.abbreviation}</a>''' )
        crossReferencedSectionHtml = f'''{top}<!--cross-reference section page-->
{navBookListParagraph}
<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*BBBLevel}oet-logo-wide.png" alt="OET wide logo"></a>
{removeDuplicateCVids( crossReferencedSectionHtml ).replace( '../byC/', '../../OET/byC/' )}{f"{NEWLINE}{xrefHtml.replace( '../byC/', '../../OET/byC/' )}" if xrefHtml else ''}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img src="{'../'*BBBLevel}OET-LogoMark-RGB-FullColor.png" alt="OET logo mark" height="15" style="float:right; margin-left:10px;"></a>
{makeBottom( BBBLevel, thisBible.abbreviation, 'relatedPassage' )}'''
        crossReferencedSectionHtml = addReferenceNavigation(crossReferencedSectionHtml)
        assert checkHtml( f'{thisBible.abbreviation} cross-referenced section', crossReferencedSectionHtml )
        assert '.htm#aC' not in crossReferencedSectionHtml and '.htm#bC' not in crossReferencedSectionHtml, crossReferencedSectionHtml
        assert not filepath.is_file(), f"{filepath=}" # Check that we're not overwriting anything
        with open( filepath, 'wt', encoding='utf-8' ) as sectionHtmlFile:
            sectionHtmlFile.write( crossReferencedSectionHtml )
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
            vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(crossReferencedSectionHtml):,} characters written to {filepath}" )

    # Create index page for this book
    # Now make the section index file for this book
    filename1 = 'index.htm'
    filepath1 = BBBFolder.joinpath( filename1 )
    top = makeTop(BBBLevel, thisBible.abbreviation, 'relatedSectionIndex', None, state, (BBB,),
            metadata=studyIndexMetadata('Related passages', BBB), canonicalPath=f'rel/{BBB}/index.htm') \
            .replace( f'''<a title="{state.BibleNames[thisBible.abbreviation]}" href="{'../'*2}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/rel/{filename1}#Top">{thisBible.abbreviation}</a>''',
                    f'''<a title="Up to {state.BibleNames[thisBible.abbreviation]}" href="{'../'*2}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/">↑{thisBible.abbreviation}</a>''' )
    crossReferencedSectionIndexHtml = f'<h1 id="Top">Index of parallel sections for {thisBible.abbreviation} {ourTidyBBBwithNotes}</h1>'
    for _nnn,startC,startV,_endC,_endV,sectionName,reasonName,_contextList,_verseEntryList,sFilename in state.sectionsListsForSections[thisBible.abbreviation][BBB]:
        if (startC,startV) not in usedParallels: continue # Only make the index for sections that we made pages for
        reasonString = '' if reasonName=='Section heading' and not state.TEST_MODE_FLAG else f' ({reasonName})' # Suppress '(Section Heading)' appendages in the list
        # NOTE: word 'Alternate ' is defined in the above OET function at start of main loop
        crossReferencedSectionIndexHtml = f'''{crossReferencedSectionIndexHtml}<p class="{'alternateHeading' if reasonName.startswith('Alternate ') else 'sectionHeading'}"><a title="View section" href="{sFilename}#Top">{'Intro' if startC=='-1' else startC}:{startV} <b>{sectionName}</b>{reasonString}</a></p>'''
        # sectionHtml = f'''{sectionHtml}<p class="sectionHeading"><a title="View section" href="{filename}#Top">{'Intro' if startC=='-1' else startC}:{startV} <b>{sectionName}</b>{reasonString}</a></p>'''
    crossReferencedSectionIndexHtml = f'''{top}<!--sections page-->
<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*BBBLevel}oet-logo-wide.png" alt="OET wide logo"></a>
{navBookListParagraph}{f'{state.JAMES_NAME_NOTE_HTML_PARAGRAPH}{NEWLINE}' if BBB=='JAM' else ''}<p class="rem">Related passages include expandable OET Literal Version comparisons. {state.OET_UNFINISHED_WARNING_HTML_TEXT}</p>
{crossReferencedSectionIndexHtml}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img src="{'../'*BBBLevel}OET-LogoMark-RGB-FullColor.png" alt="OET logo mark" height="15" style="float:right; margin-left:10px;"></a>
{makeBottom( BBBLevel, thisBible.abbreviation, 'relatedSectionIndex' )}'''
    crossReferencedSectionIndexHtml = addReferenceNavigation(crossReferencedSectionIndexHtml)
    assert checkHtml( f'{thisBible.abbreviation}', crossReferencedSectionIndexHtml )
    assert not filepath1.is_file() # Check that we're not overwriting anything
    with open( filepath1, 'wt', encoding='utf-8' ) as sectionHtmlFile:
        sectionHtmlFile.write( crossReferencedSectionIndexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(crossReferencedSectionIndexHtml):,} characters written to {filepath1}" )

    # Write a second copy of the index page up a level
    filename2 = f'{BBB}.htm'
    filepath2 = folder.joinpath( filename2 )
    top = makeTop(level, thisBible.abbreviation, 'relatedSectionIndex', None, state, (BBB,),
            metadata=studyIndexMetadata('Related passages', BBB), canonicalPath=f'rel/{BBB}/index.htm') \
            .replace( f'''<a title="{state.BibleNames[thisBible.abbreviation]}" href="{'../'*2}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/rel/{filename2}#Top">{thisBible.abbreviation}</a>''',
                      f'''<a title="Up to {state.BibleNames[thisBible.abbreviation]}" href="{'../'*2}{BibleOrgSysGlobals.makeSafeString(thisBible.abbreviation)}/">↑{thisBible.abbreviation}</a>''' )
    crossReferencedSectionIndexHtml = f'<h1 id="Top">Index of parallel sections for {thisBible.abbreviation} {ourTidyBBBwithNotes}</h1>'
    for _nnn,startC,startV,_endC,_endV,sectionName,reasonName,_contextList,_verseEntryList,sFilename in state.sectionsListsForSections[thisBible.abbreviation][BBB]:
        if (startC,startV) not in usedParallels: continue # Only make the index for sections that we made pages for
        reasonString = '' if reasonName=='Section heading' and not state.TEST_MODE_FLAG else f' ({reasonName})' # Suppress '(Section Heading)' appendages in the list
        # NOTE: word 'Alternate ' is defined in the above OET function at start of main loop
        crossReferencedSectionIndexHtml = f'''{crossReferencedSectionIndexHtml}<p class="{'alternateHeading' if reasonName.startswith('Alternate ') else 'sectionHeading'}"><a title="View section" href="{BBB}/{sFilename}#Top">{'Intro' if startC=='-1' else startC}:{startV} <b>{sectionName}</b>{reasonString}</a></p>'''
        # sectionHtml = f'''{sectionHtml}<p class="sectionHeading"><a title="View section" href="{filename}#Top">{'Intro' if startC=='-1' else startC}:{startV} <b>{sectionName}</b>{reasonString}</a></p>'''
    crossReferencedSectionIndexHtml = f'''{top}<!--sections page-->
{navBookListParagraph}{f'{state.JAMES_NAME_NOTE_HTML_PARAGRAPH}{NEWLINE}' if BBB=='JAM' else ''}<p class="rem">Related passages include expandable OET Literal Version comparisons. {state.OET_UNFINISHED_WARNING_HTML_TEXT}</p>
<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>
{crossReferencedSectionIndexHtml}<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img src="{'../'*level}OET-LogoMark-RGB-FullColor.png" alt="OET logo mark" height="15" style="float:right; margin-left:10px;"></a>
{makeBottom( level, thisBible.abbreviation, 'relatedSectionIndex' )}'''
    crossReferencedSectionIndexHtml = addReferenceNavigation(crossReferencedSectionIndexHtml)
    assert checkHtml( f'{thisBible.abbreviation}', crossReferencedSectionIndexHtml )
    assert not filepath2.is_file() # Check that we're not overwriting anything
    with open( filepath2, 'wt', encoding='utf-8' ) as sectionHtmlFile:
        sectionHtmlFile.write( crossReferencedSectionIndexHtml )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 4:
        vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(crossReferencedSectionIndexHtml):,} characters written to {filepath2}" )

    # vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  createSectionCrossReferencePagesForBook() finished processing {len(vLinks):,} {BBB} verses." )
    return True
# end of createParallelPassagePages.createSectionCrossReferencePagesForBook


def briefDemo() -> None:
    """
    Main program to handle command line parameters and then run what they want.
    """
    BibleOrgSysGlobals.introduceProgram( __name__, PROGRAM_NAME_VERSION, LAST_MODIFIED_DATE )

    # Demo the html object
    pass
# end of createParallelPassagePages.briefDemo

def fullDemo() -> None:
    """
    Full demo to check class is working
    """
    BibleOrgSysGlobals.introduceProgram( __name__, PROGRAM_NAME_VERSION, LAST_MODIFIED_DATE )

    # Demo the html object
    pass
# end of createParallelPassagePages.fullDemo

if __name__ == '__main__':
    from multiprocessing import freeze_support
    freeze_support() # Multiprocessing support for frozen Windows executables

    # Configure basic Bible Organisational System (BOS) set-up
    parser = BibleOrgSysGlobals.setup( SHORT_PROGRAM_NAME, PROGRAM_VERSION, LAST_MODIFIED_DATE )
    BibleOrgSysGlobals.addStandardOptionsAndProcess( parser )

    fullDemo()

    BibleOrgSysGlobals.closedown( PROGRAM_NAME, PROGRAM_VERSION )
# end of createParallelPassagePages.py
