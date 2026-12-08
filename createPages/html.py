#!/usr/bin/env -S uv run
# -\*- coding: utf-8 -\*-
# SPDX-FileCopyrightText: © 2023 Robert Hunt <Freely.Given.org+OBD@gmail.com>
# SPDX-License-Identifier: CC0-1.0
#
# html.py
#
# Module handling OpenBibleData html functions
#
# Copyright (C) 2023-2026 Robert Hunt
# Author: Robert Hunt <Freely.Given.org+OBD@gmail.com>
# This source code is marked with CC0 1.0 Universal.
#    To view a copy of this license, visit http://creativecommons.org

"""
Module handling html functions.

makeTop( level:int, versionAbbreviation:str|None, pageType:str, versionSpecificFileOrFolderName:str|None, state:State ) -> str
    Create the very top part of an HTML page.

    This is the HTML <head> segment, including assigning the correct CSS stylesheet.

    Note: versionAbbreviation can be None for parallel, interlinear and word pages, etc.
    (Implemented in Rust -- see createPages/Rust/src/page_chrome.rs.)
makeViewNavListParagraph( level:int, versionAbbreviation:str|None, pageType:str, state:State ) -> str
    Make the "ByDocument/BySection" bar.

    Note: versionAbbreviation can be None for parallel, interlinear and word pages, etc.
        It can also be the 'OET' pseudo version.
        Can return an empty string.
makeBookNavListParagraph( linksList:list[str], workAbbrevPlus:str, state:State, *, currentBBB:str|None=None ) -> str
makeBottom( level:int, versionAbbreviation:str|None, pageType:str, state:State ) -> str
_makeFooter( level:int, versionAbbreviation:str|None, pageType:str, state:State ) -> str
removeDuplicateCVids( html:str ) -> str
removeDuplicateFNids( where:str, html:str ) -> str
checkHtml( where:str, htmlToCheck:str, segmentOnly:bool=False ) -> bool
checkHtmlForMissingStyles( where:str, htmlToCheck:str ) -> bool
do_OET_RV_HTMLcustomisations( OET_RV_html:str ) -> str
do_OET_LV_HTMLcustomisations( OET_LV_html:str ) -> str
do_LSV_HTMLcustomisations( LSV_html:str ) -> str
do_T4T_HTMLcustomisations( T4T_html:str ) -> str
    (These four are implemented in Rust -- see createPages/Rust/src/html_customisations.rs.)
convert_adds_to_italics( htmlSegment:str, where:str|None=None ) -> str
    (Implemented in Rust -- see createPages/Rust/src/html_customisations.rs.)
handleAndExtractFootnotes( versionAbbreviation:str, verseHtml:str ) -> tuple[str,str,str]
    (Implemented in Rust -- see createPages/Rust/src/html_customisations.rs.)
stripWordLinks( html:str ) -> str
compareMSBWithBSB( where:str, MSBHtml:str, BSBHtml:str ) -> str
    Returns '(Same as BSB above)' or the MSB html with its first different word highlighted.
briefDemo() -> None
fullDemo() -> None
main calls fullDemo()


CHANGELOG:
    2023-07-20 Handled removal of #Vv navigation links to section pages (already had #CcVv)
    2023-08-07 Handle four-letter tidyBBBs
    2023-08-16 Improve byDocument navigation
    2023-08-22 Make removeDuplicateCVids work for larger books
    2023-08-30 Separate extra books in bkLst paragraph
    2023-09-25 Added search
    2023-10-10 Improved OET-LV customisations to be more selective and efficient
    2024-01-25 Added support for 'Related' sections mode
    2024-04-03 Added OET Key page
    2024-04-21 Added News page
    2024-05-15 Added HTML/CSS style matching checks
    2024-07-19 Added HTML class, id, and title validity checks and missed add processing checks
    2024-10-24 Added title pop-ups on added text classes
    2024-10-31 Added more Hebrew parallelism options
    2024-11-01 Added topic pages
    2025-01-10 Added container class to html body tag
    2025-01-15 Improved check to find newlines inside HTML title attributes
    2025-01-30 Put added ‘owner’ in quotes in HTML title field
    2025-02-02 Make book selection jump to chapter list selector (not just 1:1#Top)
    2025-02-20 Add OET missing verses link (in TEST MODE only)
    2025-02-21 Created functions
    2025-03-11 Add a couple more checks of spans in checkHtml()
    2025-05-19 Handle doubled T4T figures of speech
    2025-05-31 Added deferred loading to make KB.js work properly
    2025-06-19 Handle more of the varieties in doubled T4T figures of speech
    2025-09-09 Allow for 'kingdom' pages
    2025-12-19 Fix bug that displayed ' 2 YHN2 JHN)' etc. (losing the opening parenthesis) in the book navigation line
    2026-01-06 Added NNBSpace after parallelism markers at line beginnings
    2026-02-03 Allow uncertain ellided markings '\\add ?≡'
    2026-05-09 Upgraded to bos_books_codes_py
    2026-06-11 Handle new % (changed person) \\add format
    2026-08-22 makeTop and makeViewNavListParagraph now delegate to the Rust openbibledata_rust module (page_chrome);
                    deleted the superseded Python _makeNavigationLinks and _makeWorkNavListParagraph implementations.
    2026-08-23 Cached the output of makeBottom (by relying on the global import of state)
    2026-08-25 The OETHandlers functions are now imported from the Rust openbibledata_rust module (the Python OETHandlers.py was deleted).
    2026-08-28 Added preloadCSSStyles() so stylesheet caches are built in the parent before
                    forked multiprocessing children are created (they inherit the cache copy-on-write).
    2026-08-31 Moved a verse-text chunk's closing </span> before the sentence-break
        <br> in do_OET_LV_HTMLcustomisations so the tag is no longer left after the
        <br> (and drop any <br> that would land directly before a newline).
    2026-08-31 The Rust verse converter now wraps each paragraph-less verse in its
        own <div class="verseText"> block (closed as "</div><!--verseText-->").  The
        companion customisation moves any sentence-break <br> that lands before such
        a block's closing tag to after it, keeping </div><!--verseText--> contiguous
        and dropping the now-redundant trailing <br>.
     2026-09-08 Fixed spurious "CSS style not in stylesheet" errors in checkHtmlForMissingStyles:
                merge common.css into the page's own stylesheet by unioning the element lists
                (so e.g. span.d from BibleWord.css isn't clobbered by p.d from common.css), and
                treat an empty-string element entry (from generic selectors like '.hebVrb {')
                as meaning 'any element' when checking each class.
    2026-09-09 Handle two consecutive divs in common.css
    2026-09-09 removeDuplicateCVids and removeDuplicateFNids now call the Rust openbibledata_rust ports
    2026-09-16 do_OET_RV_HTMLcustomisations, do_OET_LV_HTMLcustomisations, do_LSV_HTMLcustomisations
                and do_T4T_HTMLcustomisations now delegate to the Rust byte-identical ports in
                createPages/Rust/src/html_customisations.rs; the superseded Python implementations
                (and the RV_ADD_REGEX, digitPunctDigitRegex and T4T_FOS_TYPES helpers they needed)
                were removed.
    2026-09-16 Updated for new VerseList pages
    2026-09-17 convert_adds_to_italics and handleAndExtractFootnotes now delegate to the Rust
                byte-identical ports in createPages/Rust/src/html_customisations.rs; the
                superseded Python implementations (and the footnoteRegex helper) were removed.
     2026-09-17 checkHtmlForMissingStyles now delegates to the Rust byte-identical port in
                createPages/Rust/src/missing_styles.rs (which also owns the stylesheet
                parsing/merging and a per-line class scan); the Python classRegex helper was
                removed. preloadCSSStyles() now also warms the Rust-side caches.
    2026-10-03 Added do_GHT_HTMLcustomisations( where:str, GHT_html:str ) -> str
    2026-10-23 Recognise small.class selectors in the Python CSS loader, matching Rust.
    2026-10-24 Add book-list colour groups and retain each selected book's group and size.
    2026-10-24 Apply consistent OET/traditional book navigation, retaining names for the selected book.
    2026-11-01 Mark additional books in OET menus for the persistent 66/all display preference.
    2026-11-01 Add shared Bible navigation with mapped version/mode destinations.
    2026-11-01 Remove external Pagefind stylesheet handling.
    2026-11-01 Carry the current Bible version into Search links.
    2026-11-01 Colour independent views together in the version selector.
    2026-11-05 Accept plain-text titles and descriptions from individual page generators.
    2026-11-05 Share metadata encoding with complete reference indexes.
    2026-11-05 Accept a site-relative path for a preferred public URL.
    2026-11-09 Link the footer's full OET name directly to the preferred project domain.
    2026-11-11 Document the updated-measure marker in OET-RV customisations.
    2026-11-20 Don't underline the preceding space when a hideable book (e.g., INT/FRT) is selected.
    2026-11-30 Add compareMSBWithBSB() which ignores Greek/Hebrew word links when comparing.
    2026-12-08 Add readingPlansIndex and readingPlan page types.
    2026-12-08 Recognise table/tr/th/td/ul/label/details.class selectors in the Python CSS loader, matching Rust.
    2026-12-09 compareMSBWithBSB() never highlights whitespace (e.g., the '\\n' before a '<br>'), but the next word instead.
"""
import logging
import re
from datetime import datetime
from collections import defaultdict
from functools import cache
from xml.sax.saxutils import quoteattr
from pageMetadata import escapedMetadata, publicCanonicalUrl

import BibleOrgSys.BibleOrgSysGlobals as BibleOrgSysGlobals
from BibleOrgSys.BibleOrgSysGlobals import fnPrint, vPrint, dPrint, BOOKLIST_OT39, BOOKLIST_NT27
import bos_books_codes_py
import openbibledata_rust

from settings import State, state
from openbibledata_rust import checkHtml as _rustCheckHtml
from navigation import VERSE_BOOK_NAVIGATION_VIEWS, usesOETBookNames, bookNavigationOrder, bookAbbreviation, bookName
from openbibledata_rust import (
    do_OET_RV_HTMLcustomisations as _rustDo_OET_RV_HTMLcustomisations,
    do_OET_LV_HTMLcustomisations as _rustDo_OET_LV_HTMLcustomisations,
    do_LSV_HTMLcustomisations as _rustDo_LSV_HTMLcustomisations,
    do_T4T_HTMLcustomisations as _rustDo_T4T_HTMLcustomisations,
    convertAddsToItalics as _rustDo_convertAddsToItalics,
    handleAndExtractFootnotes as _rustDo_handleAndExtractFootnotes,
    checkHtmlForMissingStyles as _rustCheckHtmlForMissingStyles,
    preloadCSSStyles as _rustPreloadCSSStyles,
)


LAST_MODIFIED_DATE = '2026-12-09' # by RJH
SHORT_PROGRAM_NAME = "html"
PROGRAM_NAME = "OpenBibleData HTML functions"
PROGRAM_VERSION = '1.0.16'
PROGRAM_NAME_VERSION = f'{SHORT_PROGRAM_NAME} v{PROGRAM_VERSION}'

DEBUGGING_THIS_MODULE = False

NEWLINE = '\n'


KNOWN_PAGE_TYPES = ('site', 'TopIndex', 'details', 'AllDetails',
                    'book','bookIndex', 'chapter','chapterIndex', 'section','sectionIndex',
                    'relatedPassage','relatedSectionIndex',
                    'topicPassages','topicsIndex', 'readingPlansIndex','readingPlan', 'kingdom',
                    'parallelVerse', 'interlinearVerse', 'simpleVerse',
                    'dictionaryMainIndex','dictionaryLetterIndex','dictionaryEntry','dictionaryIntro',
                    'word','lemma','morpheme', 'person','location', 'statistics', 'StrongsPage',
                    'wordIndex','lemmaIndex','morphemeIndex', 'personIndex','locationIndex',
                        'statisticsIndex', 'referenceIndex','StrongsIndex', 'kingdomIndex',
                    'search', 'about', 'news', 'OETKey')

_pageChromeConfigCache = None # (id(state), openbibledata_rust.PageChromeConfig) -- see _getPageChromeConfig
def _getPageChromeConfig( state:State ):
    """
    Return the Rust snapshot of the State data needed by the page-top builders.

    The snapshot (version list, decorations, names, safe names, preloaded
    book sets, etc.) is extracted once per State object and reused for every
    page, so generating page tops involves no Python attribute access at all.
    Assumes those State fields are settled before page creation starts
    (which Bibles.loadBibles guarantees).
    """
    global _pageChromeConfigCache
    if _pageChromeConfigCache is None or _pageChromeConfigCache[0] != id(state):
        _pageChromeConfigCache = (id(state), openbibledata_rust.PageChromeConfig(state))
    return _pageChromeConfigCache[1]
# end of html._getPageChromeConfig

def makeTop( level:int, versionAbbreviation:str|None, pageType:str, versionSpecificFileOrFolderName:str|None, state:State,
             navigationReference:tuple=(), *, metadata:tuple[str,str]|None=None, canonicalPath:str|None=None ) -> str:
    """
    Create the very top part of an HTML page.

    This is the HTML <head> segment, including assigning the correct CSS stylesheet
        with the 'About', 'News', and 'OET Key' links at the top of the page
            and including the list of versions underneath that line.

    Note: versionAbbreviation can be None for parallel, interlinear and word pages, etc.

    Pass metadata=(plain title, plain description) to fill the head here.
    Older callers fill the title and keyword placeholders themselves.
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"makeTop( {level}, {versionAbbreviation}, {pageType}, {versionSpecificFileOrFolderName} )" )
    assert pageType in KNOWN_PAGE_TYPES, f"makeTop {level=} {versionAbbreviation=} {pageType=}"

    from navigation import mapHtmlLinks
    from bibleNavigation import bibleNavigation,colourIndependentViews,PAGE_MODES,pageReference
    top = openbibledata_rust.make_top( _getPageChromeConfig(state), level, pageType, versionAbbreviation, versionSpecificFileOrFolderName )
    if versionAbbreviation:
        from urllib.parse import urlencode
        query = {'version': versionAbbreviation}
        reference = navigationReference or pageReference(versionSpecificFileOrFolderName)
        book = reference[0] if reference else None
        if book and bos_books_codes_py.is_valid_bos_book_code(book):
            query['fromBook'] = book
        top = top.replace('Search.htm"', f'Search.htm?{urlencode(query).replace("&", "&amp;")}"')
    if pageType in PAGE_MODES:
        top=bibleNavigation(top,level,versionAbbreviation,pageType,versionSpecificFileOrFolderName,state,navigationReference)
    else:
        top=mapHtmlLinks(top, versionAbbreviation or 'OET', level, state, versionBar=True)
    top = colourIndependentViews(top)
    if metadata is not None:
        title, description = escapedMetadata(metadata, state.TEST_MODE_FLAG)
        top = top.replace('__TITLE__', title, 1).replace(
            'name="keywords" content="__KEYWORDS__"',
            f'name="description" content="{description}"', 1)
    if canonicalPath and (url := publicCanonicalUrl(state, canonicalPath)):
        top = top.replace('</head>', f'  <link rel="canonical" href={quoteattr(url)}>\n</head>', 1)
    return top
# end of html.makeTop


def makeViewNavListParagraph( level:int, versionAbbreviation:str|None, pageType:str, state:State ) -> str:
    """
    Make the "ByDocument/BySection" bar.

    Note: versionAbbreviation can be None for parallel, interlinear and word pages, etc.
        It can also be the 'OET' pseudo version.
        Can return an empty string.

    The actual work is done by the Rust make_view_nav_list in openbibledata_rust.
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"makeViewNavListParagraph( {level}, {versionAbbreviation}, {pageType} )" )

    return openbibledata_rust.make_view_nav_list( _getPageChromeConfig(state), level, pageType, versionAbbreviation )
# end of html.makeViewNavListParagraph


HTML_PLUS_LIST = list(VERSE_BOOK_NAVIGATION_VIEWS)
OET_HTML_PLUS_LIST = ['OET'] + HTML_PLUS_LIST
def makeBookNavListParagraph( linksList:list[str], workAbbrevPlus:str, state:State, *, currentBBB:str|None=None ) -> str:
    """
    Create a 'bkLst' paragraph with the book abbreviation links
        preceded by the work abbreviation (non-link) if specified.

    linksList contains links like '<a title="Generic front matter" href="FRT.htm#Top">FRT</a>', '<a title="Jonah" href="JNA.htm#Top">JNA</a>', '<a title="Mark" href="MRK.htm#Top">MARK</a>'

    workAbbrevPlus is where we're coming from, and can contain a version abbreviation or something like 'interlinearVerse'

    Derive book identities from destinations, not the displayed names. Apply the
    containing page's order, abbreviations and titles centrally, including the
    optional selected (unlinked) book.
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"makeBookNavListParagraph( {linksList}, {workAbbrevPlus}, ... )" )
    assert workAbbrevPlus in state.preloadedBibles \
        or workAbbrevPlus in OET_HTML_PLUS_LIST \
        or workAbbrevPlus == 'Related OET-RV', workAbbrevPlus

    prefix = (['TEST',workAbbrevPlus] if state.TEST_MODE_FLAG else [workAbbrevPlus]) if workAbbrevPlus else (['TEST'] if state.TEST_MODE_FLAG else [])
    newList = [' '.join(prefix)]
    bookLinks = {}
    for aLink in linksList:
        hrefMatch = re.search(r'href="([^"]+)"', aLink)
        assert hrefMatch, f'Missing book destination in {workAbbrevPlus}: {aLink}'
        href = hrefMatch[1]
        bookCodes = re.findall(r'(?:^|/)([A-Z0-9]{3})(?=[/._#]|$)', href)
        assert bookCodes, f'Missing book code in {workAbbrevPlus}: {aLink}'
        BBB = bookCodes[-1] # The version folder can itself be a three-letter code.
        assert bos_books_codes_py.is_valid_bos_book_code(BBB), f'Bad {BBB=} in {workAbbrevPlus}: {aLink}'
        if BBB in ('FRT','INT') and workAbbrevPlus in HTML_PLUS_LIST:
            continue
        if workAbbrevPlus in HTML_PLUS_LIST: # they're all byVerse options
            assert href.endswith('.htm#Top'), f'{href=} {workAbbrevPlus=}'
            href = href.removesuffix('.htm#Top').removesuffix('/index') + '/C1V1.htm#chLst'
        assert BBB not in bookLinks, f'Duplicate {BBB=} in {workAbbrevPlus} book navigation'
        bookLinks[BBB] = href

    assert currentBBB is None or currentBBB in bookLinks, f'Missing selected {currentBBB=} in {workAbbrevPlus} book navigation'
    for BBB in bookNavigationOrder(bookLinks, workAbbrevPlus):
        label = bookAbbreviation(BBB, workAbbrevPlus, addNotes=True)
        if BBB in ('INT','FRT','OTH','GLS','XXA','XXB','XXC','XXD'):
            bookClasses = ['XX']
        elif BBB in BOOKLIST_OT39:
            bookClasses = ['OT']
        elif BBB in BOOKLIST_NT27:
            bookClasses = ['NT']
        else: # DC book
            bookClasses = ['DC']
        if BBB in ('INT','FRT'):
            bookClasses.append('frontMatter')
        elif BBB in ('GEN','EXO','LEV','NUM','DEU'):
            bookClasses.append('Pentateuch')
        elif BBB in ('PSA','PRO'):
            bookClasses.append('PsalmsProverbs')
        elif BBB in ('MAT','MRK','LUK','JHN','ACT'):
            bookClasses.append('GospelsActs')
        elif BBB in ('ROM','CO1','CO2','GAL','EPH','PHP','COL','TH1','TH2','TI1','TI2','TIT','PHM'):
            bookClasses.append('PaulLetters')
        contents = label if BBB == currentBBB \
                    else f'<a title="{bookName(BBB, workAbbrevPlus)}" href="{bookLinks[BBB]}">{label}</a>'
        separator = ' ' if any(newList) else ''
        if usesOETBookNames(workAbbrevPlus) and BBB not in BOOKLIST_OT39 and BBB not in BOOKLIST_NT27:
            # Hide the separator with the book, avoiding gaps where omitted books were.
            # The selected styling goes on an inner span so that the separator isn't underlined.
            if BBB == currentBBB:
                contents = f'<span class="selectedBook">{contents}</span>'
            newList.append(f'<span class="{" ".join(bookClasses)}" data-oet-books="all">{separator}{contents}</span>')
        else:
            if BBB == currentBBB:
                bookClasses.append('selectedBook')
            newList.append(f'{separator}<span class="{" ".join(bookClasses)}">{contents}</span>')

    return f'''<p class="bkLst">{''.join( newList )}</p><!--bkLst-->'''
# end of html.makeBookNavListParagraph


# NOTE: We imported state at the module level so it didn't have to be a parameter
@cache
def makeBottom( level:int, versionAbbreviation:str|None, pageType:str ) -> str:
    """
    Create the very bottom part of an HTML page.
    """
    # fnPrint( DEBUGGING_THIS_MODULE, f"makeBottom()" )
    assert pageType in KNOWN_PAGE_TYPES, f"{level=} {pageType=}"

    return f'{_makeFooter( level, versionAbbreviation, pageType )}</body></html>'
# end of html.makeBottom

def _makeFooter( level:int, versionAbbreviation:str|None, pageType:str ) -> str:
    """
    Create any links or site map that follow the main content on the page.
    """
    # from createSitePages import PROGRAM_NAME_VERSION as SITE_PROGRAM_NAME_VERSION

    # fnPrint( DEBUGGING_THIS_MODULE, f"_makeFooter()" )

    html = f"""<div class="footer" id="footer">
<p class="copyright" id="Bottom"><small><em>{'TEST ' if state.TEST_MODE_FLAG else ''}{state.SITE_NAME}</em> site {state.SITE_COPYRIGHT} <a href="https://Freely-Given.org">Freely-Given.org</a>.
<br>Python source code for creating these static pages is available <a href="https://GitHub.com/Freely-Given-org/OpenBibleData">on GitHub</a> under an <a href="https://GitHub.com/Freely-Given-org/OpenBibleData/blob/main/LICENSE">open licence</a>.{f'{datetime.now().strftime('<br> (Page created: %Y-%m-%d %H:%M')} by {state.SITE_ABBREVIATION} {state.OBD_PROGRAM_VERSION_NUMBER_STRING} with OET {state.OET_VERSION_NUMBER_STRING})' if state.TEST_MODE_FLAG else ''}</small></p>
<p class="copyright"><small>For Bible data copyrights, see the <a href="{'../'*level}AllDetails.htm#Top">details</a> for each displayed Bible version.</small></p>
{f'''<p class="note"><small>Visit the <a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible/"><img src="{'../'*level}OET-LogoMark-RGB-FullColor.png" alt="" height="20"> <em>Open English Translation (OET)</em></a> main site.</small></p><!--note-->\n''' if not versionAbbreviation or 'OET' not in versionAbbreviation else ''}</div><!--footer-->"""
    return html
# end of html._makeFooter

def removeDuplicateCVids( html:str ) -> str:
    """
    Where we have OET parallel RV and LV, we get doubled ids like <span id="V6"></span><span class="v" id="C2V6">

    This function removes the second id field in each case (which should be in the LV text).

    # Assert statements are disabled because this function can be quite slow for an entire OET book

    Ported to Rust (openbibledata_rust.remove_duplicate_c_vids) for speed.
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 3:
        vPrint( 'Info', DEBUGGING_THIS_MODULE, f"  Removing duplicate IDs (#CV & #V) for ({len(html):,} chars)…" )

    return openbibledata_rust.removeDuplicateCVids( html )
# end of html.removeDuplicateCVids

def removeDuplicateFNids( where:str, html:str ) -> str:
    """
    Where we have translated or transliterated footnotes (in parallel verse displays),
        we get doubled ids like <p class="fn" id="fnClVg1">

    This function removes the second id field in each case (which should be in the translated/transliterated footnote).

    # Assert statements are disabled because this function can be quite slow for an entire OET book

    Ported to Rust (openbibledata_rust.remove_duplicate_fnids) for speed.
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 3:
        vPrint( 'Info', DEBUGGING_THIS_MODULE, f"  Removing duplicate footnote IDs for {where} ({len(html):,} chars)…" )

    return openbibledata_rust.removeDuplicateFNids( where, html )
# end of html.removeDuplicateFNids


# These regexs have an extra bit to also allow for a nl inside the double-quotes (re.MULTILINE didn't seem to work for us)
# classAttributeRegex = re.compile( 'class="([^"]+?)"|class="([^"]+?)$' )
# idAttributeRegex = re.compile( 'id="([^"]+?)"|id="([^"]+?)$' )
# titleAttributeRegex = re.compile( 'title="([^"]+?)"|title="([^"]+?)$' )
def checkHtml( where:str, htmlToCheck:str, segmentOnly:bool=False ) -> bool:
    """
    Just do some very quick and basic tests
        that our HTML makes some sense.

    Throws an AssertError or a ValueError for any problems.

    The core validation logic is implemented in Rust (openbibledata_rust.checkHtml) for speed.
    This Python wrapper handles:
      - The wasted <br> fix (mutation of htmlToCheck)
      - CSS style checking (checkHtmlForMissingStyles)
      - TopIndex summary output
    """
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag:
        fnPrint( DEBUGGING_THIS_MODULE, f"checkHtml( {where}, {len(htmlToCheck)} )" )

    # Fix wasted <br> before close tags (Python-side mutation)
    if '\n<br></p>' in htmlToCheck or '\n<br></span>' in htmlToCheck:
        logging.warning( f"checkHtml '{where}' {segmentOnly=} needed to fix wasted <br> in {htmlToCheck=}" )
        htmlToCheck = htmlToCheck.replace( '\n<br></span></span></p>', '</span></span></p>' ).replace( '\n<br></span></p>', '</span></p>' ).replace( '\n<br></p>', '</p>' )

    # Delegate all validation checks to the Rust implementation
    _rustCheckHtml( where, htmlToCheck, segmentOnly )

    if segmentOnly:
        return True

    assert htmlToCheck.count( ' id="Top"' ) == 1, f"{htmlToCheck.count(' id="Top"')} Tops in {where}"
    assert htmlToCheck.count( ' id="Bottom"' ) <= 1, f"{htmlToCheck.count(' id="Bottom"')} Bottoms in {where}"

    # See if all our classes/styles exist in the stylesheet
    result = checkHtmlForMissingStyles( where, htmlToCheck )
    if where == 'TopIndex': # that's the final page that we build
        # so we output extra info here
        for mm,msg in enumerate( COLLECTED_MESSAGES, start=1 ):
            logging.critical( f"Missing CSS style {mm}/{len(COLLECTED_MESSAGES)}: {msg}" )
        # if 1 or not state.TEST_MODE_FLAG:
        for someStylesheetName,someStyleDict in cachedStyleDicts.items():
            # Only report stylesheets that were actually used by (parent-side) pages,
            #   otherwise a stylesheet preloaded for forked children but never used by
            #   the parent itself would look spuriously all-unused.
            anyUsed = any( sdValue for sdKey,sdValue in someStyleDict.items() if sdKey.startswith( 'used_' ) )
            unusedList = [sdKey[5:] for sdKey,sdValue in someStyleDict.items() if sdKey.startswith( 'used_') and not sdValue]
            if anyUsed and unusedList:
                logging.warning( f"UNUSED STYLES in {someStylesheetName} were ({len(unusedList)})/({len(someStyleDict)}) {unusedList=}" )

    return result
# end of html.checkHtml


cachedStyleDicts = {}

# Every stylesheet that can appear in a page's <head>.
#   (Hand-kept in step with the Rust css_filename_for mapping in page_chrome.rs.)
PAGE_STYLESHEET_NAMES = (
    'OETChapter.css', 'BibleChapter.css',
    'ParallelPassages.css', 'TopicalPassages.css',
    'ParallelVerses.css', 'InterlinearVerse.css',
    'BibleWord.css', 'BibleDict.css', 'BibleSite.css',
)

def preloadCSSStyles() -> None:
    """
    Load every stylesheet into the module-level cache BEFORE any forked
    multiprocessing children are created.

    Forked children inherit cachedStyleDicts copy-on-write; doing this in the
    parent means each child (and the parent) shares the same already-parsed
    dictionaries instead of each re-reading the CSS files independently.
    """
    for stylesheetName in PAGE_STYLESHEET_NAMES:
        loadCSSStyles( stylesheetName )
    # Also warm the Rust-side stylesheet caches (the actual scan now runs there)
    _rustPreloadCSSStyles()
# end of html.preloadCSSStyles


# Elements whose element.class selectors are recognised generically
#   (the same class may start several lines, e.g., 'table.plan {' then 'table.plan td {').
#   Hand-kept in step with Rust missing_styles::GENERIC_CLASSED_ELEMENTS.
GENERIC_CLASSED_ELEMENTS = ('table', 'tr', 'th', 'td', 'ul', 'label', 'details')
GENERIC_CLASS_NAME_END_REGEX = re.compile( r'[ :,{\[]' )

def loadCSSStyles( lsStylesheetName:str ) -> dict[str,bool|list[str]]:
    """
    Load the stylesheet and cache it for next time.

    Adds a used_{} entry (set to False) so we can set at the end,
        which stylesheet entries are never used.
    """
    if lsStylesheetName in cachedStyleDicts:
        return cachedStyleDicts[lsStylesheetName]

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.debugFlag or BibleOrgSysGlobals.verbosityLevel >= 3:
        dPrint( 'Info', DEBUGGING_THIS_MODULE, f"loadCSSStyles {lsStylesheetName=}" )
    with open( lsStylesheetName, 'rt', encoding='utf-8') as ssFile:
        lsStyleDict = defaultdict( list )
        for ssLine in ssFile:
            if ' + ' in ssLine: continue # Don't need these
            # print( f"  {ssLine=}" )
            if ssLine.startswith( 'select.' ):
                className = ssLine[7:].split( ' ', 1 )[0]
                if lsStylesheetName == 'common.css':
                    className = className.removesuffix( ',\n' )
                print( f"    select {className=}")
                assert ' ' not in className and ',' not in className, f"{className=}"
                # assert 'select' not in lsStyleDict[className], f"{lsStylesheetName=} {className=} {lsStyleDict[className]=}"
                if 'select' not in lsStyleDict[className]:
                    lsStyleDict[className].append( 'select' )
                    lsStyleDict[f'used_{className}'] = False
            elif ssLine.startswith( 'button.' ):
                className = ssLine[7:].split( '{', 1 )[0].replace(':',',').split( ',', 1 )[0].rstrip()
                # print( f"    button {className=}")
                assert ' ' not in className and ',' not in className, f"{className=}"
                # assert 'button' not in lsStyleDict[className], f"{lsStylesheetName=} {className=} {lsStyleDict[className]=}"
                if 'button' not in lsStyleDict[className]:
                    lsStyleDict[className].append( 'button' )
                    lsStyleDict[f'used_{className}'] = False
            elif ssLine.startswith( 'span.' ):
                className = ssLine[5:].split( ' ', 1 )[0]
                # print( f"    span {className=}")
                if lsStylesheetName == 'common.css':
                    className = className.removesuffix( ',\n' )
                assert ' ' not in className and ',' not in className, f"{className=}"
                if lsStylesheetName != 'common.css':
                    assert 'span' not in lsStyleDict[className], f"Duplicated entry in {lsStylesheetName=} {className=} {lsStyleDict[className]=}"
                lsStyleDict[className].append( 'span' )
                lsStyleDict[f'used_{className}'] = False
            elif ssLine.startswith( 'p.' ):
                classNames = ssLine[2:].split( ' ', 1 )[0]
                # print( f"    p {classNames=} {ssLine[len(classNames)+4:]=}")
                for className in classNames.split( ',' ):
                    className = className.replace( 'p.', '' )
                    # if not ssLine[len(className)+4:].startswith( '+ '): # p.mt1 + p.mt2, p.mt2 + p.mt1 { margin-top:-0.5em; }
                    assert ' ' not in className and ',' not in className, f"{lsStylesheetName=} {className=}"
                    if lsStylesheetName != 'common.css':
                        assert 'p' not in lsStyleDict[className], f"{lsStylesheetName=} {className=} {lsStyleDict[className]=}"
                    lsStyleDict[className].append( 'p' )
                    lsStyleDict[f'used_{className}'] = False
            elif ssLine.startswith( 'div.' ):
                className, rest = ssLine[4:].split( ' ', 1 )
                # print( f"    div {className=}")
                assert ' ' not in className and ',' not in className, f"{className=}"
                if lsStylesheetName != 'common.css':
                    assert 'div' not in lsStyleDict[className], f"DIV already in {lsStyleDict[className]=} {ssLine=}"
                lsStyleDict[className].append( 'div' )
                lsStyleDict[f'used_{className}'] = False
                if rest.startswith( 'div.' ): # Handle a line like 'div.topLine div.themeControls {'
                    className = rest[4:].split( ' ', 1 )[0]
                    # print( f"    div {className=}"); halt
                    assert ' ' not in className and ',' not in className, f"{className=}"
                    if lsStylesheetName != 'common.css':
                        assert 'div' not in lsStyleDict[className], f"DIV already in {lsStyleDict[className]=} {ssLine=}"
                    lsStyleDict[className].append( 'div' )
                    lsStyleDict[f'used_{className}'] = False
            elif ssLine.startswith( 'h1.' ) or ssLine.startswith( 'h2.' ):
                elementName = ssLine[:2]
                className = ssLine[3:].split( ' ', 1 )[0]
                # print( f"    {elementName} {className=}")
                if className.endswith( ',' ): className = className[:-1] # Can have h1.PromisedLand, p.PromisedLand { color:gold; }
                assert ' ' not in className and ',' not in className, f"{className=}"
                assert elementName not in lsStyleDict[className]
                lsStyleDict[className].append( elementName )
                lsStyleDict[f'used_{className}'] = False
            elif ssLine.startswith( 'ol.' ):
                elementName = ssLine[:2]
                className = ssLine[3:].split( ' ', 1 )[0]
                # print( f"    {elementName} {className=}")
                assert ' ' not in className and ',' not in className, f"{className=}"
                if className not in ('verse',): # In InterlinearVerse.css these are specified for each language
                    assert 'ol' not in lsStyleDict[className], f"{className=} {lsStyleDict[className]=} {ssLine=}"
                if 'ol' not in lsStyleDict[className]:
                    lsStyleDict[className].append( 'ol' )
                    lsStyleDict[f'used_{className}'] = False
            elif ssLine.startswith( 'li.' ):
                elementName = ssLine[:2]
                className = ssLine[3:].split( ' ', 1 )[0]
                # print( f"    {elementName} {className=}")
                assert ' ' not in className and ',' not in className, f"{className=}"
                assert elementName not in lsStyleDict[className]
                lsStyleDict[className].append( elementName )
                lsStyleDict[f'used_{className}'] = False
            elif ssLine.startswith( 'small.' ):
                className = ssLine[6:].split( ' ', 1 )[0]
                assert ' ' not in className and ',' not in className, f"{className=}"
                assert 'small' not in lsStyleDict[className]
                lsStyleDict[className].append( 'small' )
                lsStyleDict[f'used_{className}'] = False
            elif ssLine.startswith( 'body.' ):
                elementName = ssLine[:4]
                className = ssLine[5:].split( ' ', 1 )[0]
                # print( f"    {elementName} {className=}")
                assert ' ' not in className and ',' not in className, f"{className=}"
                assert elementName not in lsStyleDict[className]
                lsStyleDict[className].append( elementName )
                lsStyleDict[f'used_{className}'] = False
            elif ssLine.startswith( 'img.' ):
                elementName = ssLine[:3]
                className = ssLine[4:].split( ' ', 1 )[0]
                # print( f"    {elementName} {className=}")
                assert ' ' not in className and ',' not in className, f"{className=}"
                assert elementName not in lsStyleDict[className]
                lsStyleDict[className].append( elementName )
                lsStyleDict[f'used_{className}'] = False
            elif ssLine.startswith( 'hr.' ):
                elementName = ssLine[:2]
                className = ssLine[3:].split( ' ', 1 )[0]
                # print( f"    {lsStylesheetName} {elementName} {className=}")
                assert ' ' not in className and ',' not in className, f"{className=}"
                assert elementName not in lsStyleDict[className]
                lsStyleDict[className].append( elementName )
                lsStyleDict[f'used_{className}'] = False
            elif ssLine.startswith( 'a.' ):
                elementName = ssLine[:1]
                className = ssLine[2:].split( ' ', 1 )[0]
                # print( f"    {elementName} {className=}")
                assert ' ' not in className and ',' not in className, f"{className=}"
                assert elementName not in lsStyleDict[className]
                lsStyleDict[className].append( elementName )
                lsStyleDict[f'used_{className}'] = False
            elif (elementName := ssLine.split( '.', 1 )[0]) in GENERIC_CLASSED_ELEMENTS:
                # e.g., 'td.plnDay { ...', 'table.plan td {', 'details.plnSettings summary {'
                className = GENERIC_CLASS_NAME_END_REGEX.split( ssLine[len(elementName)+1:], 1 )[0]
                assert className, f"{elementName} class missing in {lsStylesheetName=} {ssLine=}"
                if elementName not in lsStyleDict[className]:
                    lsStyleDict[className].append( elementName )
                    lsStyleDict[f'used_{className}'] = False
            elif ssLine.startswith( '.' ):
                className = ssLine[1:].split( ' ', 1 )[0]
                # print( f"    {className=} {ssLine[len(className)+2:]=}")
                assert ' ' not in className and ',' not in className, f"{className=}"
                if not ssLine[len(className)+2:].startswith( 'a {'): # .wrkLst a { text-decoration:none; color:white; }
                    assert '' not in lsStyleDict[className]
                    lsStyleDict[className].append( '' )
                    lsStyleDict[f'used_{className}'] = False
    # print( f"{lsStylesheetName=} ({len(lsStyleDict)//2}) {lsStyleDict=}" )
    cachedStyleDicts[lsStylesheetName] = lsStyleDict
    return lsStyleDict
# end of loadCSSStyles function

COLLECTED_MESSAGES = []
def checkHtmlForMissingStyles( where:str, htmlToCheck:str ) -> bool:
    """
    Given an html page,
        determine the stylesheet and load it if not already cached,
        and then check that all classes are in the stylesheet.

    The CSS parsing, page+common.css merging, and per-line class scanning are
    implemented in Rust (openbibledata_rust.checkHtmlForMissingStyles) for speed;
    this wrapper reports the missing (element.class) pairs it returns.
    """
    for elementName,className,stylesheetName in _rustCheckHtmlForMissingStyles( where, htmlToCheck ):
        msg = f"{elementName}.{className} not in {stylesheetName}"
        if msg not in COLLECTED_MESSAGES:
            COLLECTED_MESSAGES.append( msg )
            logging.critical( f"{len(COLLECTED_MESSAGES)}: CSS style {msg} in {where=}" )
    return True
# end of html.checkHtmlForMissingStyles


def convert_adds_to_italics( htmlSegment:str, where:str|None=None ) -> str:
    """
    """
    # Hardwire added words in non-OET versions to italics
    return _rustDo_convertAddsToItalics( htmlSegment )
# end of html.convert_adds_to_italics


def do_OET_RV_HTMLcustomisations( where:str, OET_RV_html:str ) -> str:
    """
    OET-RV is formatted in paragraphs.

    Handle the various OET-RV "/add" fields, including updated measures,
        plus the parallelism markers in Psalms and other poetry.

    See https://OpenEnglishTranslation.Bible/Resources/Formats for descriptions of add subfields.
    """
    return _rustDo_OET_RV_HTMLcustomisations( where, OET_RV_html )
# end of html.do_OET_RV_HTMLcustomisations


def do_OET_LV_HTMLcustomisations( where:str, OET_LV_html:str ) -> str:
    """
    OET-LV is often formatted as a new line for each sentence.

    We have to protect fields like periods in '../C2_V2.htm' from corruption
        (and then restore them again of course).

    See https://OpenEnglishTranslation.Bible/Resources/Formats for descriptions of add subfields.
    """
    return _rustDo_OET_LV_HTMLcustomisations( where, OET_LV_html )
# end of html.do_OET_LV_HTMLcustomisations


def do_GHT_HTMLcustomisations( where:str, GHT_html:str ) -> str:
    """
    Mark dative and genitive portions
    """
    searchIx = 0
    for _x1 in range( 14 ):
        startIx = GHT_html.find( 'to{', searchIx )
        if startIx == -1: break
        endIx = GHT_html.find( '}', startIx+3 )
        if endIx == -1: #it probably closes in the next verse
            endIx = len( GHT_html )
        # We add in a space before the opening curly bracket
        GHT_html = f'{GHT_html[:startIx]}<span class="grkDat">to {GHT_html[startIx+2:endIx+1]}</span>{GHT_html[endIx+1:]}'
        searchIx = endIx + 27 # Aprox num of added chars
    else: print( f"do_GHT_HTMLcustomisations {where=}" ); need_to_expand_x1_range

    searchIx = 0
    for _x2 in range( 18 ): # Luk 3:1 has 17 genitives
        startIx = GHT_html.find( 'of{', searchIx )
        if startIx == -1: break
        endIx = GHT_html.find( '}', startIx+3 )
        if endIx == -1: #it probably closes in the next verse, e.g., Rev 1:10
            endIx = len( GHT_html )
        # We add in a space before the opening curly bracket
        GHT_html = f'{GHT_html[:startIx]}<span class="grkGen">of {GHT_html[startIx+2:endIx+1]}</span>{GHT_html[endIx+1:]}'
        searchIx = endIx + 27 # Aprox num of added chars
    else: print( f"do_GHT_HTMLcustomisations {where=}" ); need_to_expand_x2_range

    return GHT_html \
        .replace( 'Not ', '<span class="grkNeg">Not</span> ' ).replace( 'Not[', '<span class="grkNeg">Not</span>[' )
# end of html.do_GHT_HTMLcustomisations


def do_LSV_HTMLcustomisations( where:str, LSV_html:str ) -> str:
    """
    LSV has lines like:
        v 7 “\\w Blessed|strong="G3107"\\w* [\\w are|strong="G3588"\\w*] \\w they|strong="G2532"\\w* \\w whose|strong="G3739"\\w* lawless \\w acts|strong="G4160"\\w* \\w were|strong="G3588"\\w* forgiven, || \\w And|strong="G2532"\\w* \\w whose|strong="G3739"\\w* \\w sins|strong="G3900"\\w* \\w were|strong="G3588"\\w* \\w covered|strong="G1943"\\w*;

    We need to change the two parallel lines to <br>.
    """
    return _rustDo_LSV_HTMLcustomisations( where, LSV_html )
# end of html.do_LSV_HTMLcustomisations


def do_T4T_HTMLcustomisations( where:str, T4T_html:str ) -> str:
    """
    T4T has:
        We have tried to indicate the beginning of an alternative by a ‘◄’ and the ending of each alternative by a ‘►’.
        We have identified the different figures of speech where each occurs in the text, but these symbols are hidden in the data-file.
            [APO] = apostrophe
            [CHI] = chiasmus
            [DOU] = doublet
            [EUP] = euphemism
            [HEN] = hendiadys
            [HYP] = hyperbole
            [IDM] = idiom
            [IRO] = irony
            [LIT] = litotes
            [MET] = metaphor
            [MTY] = metonymy
            [PRS] = personification
            [RHQ] = rhetorical question
            [SIM] = simile
            [SYM] = symbol
            [SAR] = sarcasm
            [SYN] = synecdoche
            [TRI] = triple
    It also has things like [EUP, MTY] and [EUP/MTY]
    """
    return _rustDo_T4T_HTMLcustomisations( where, T4T_html )
# end of html.do_T4T_HTMLcustomisations


def handleAndExtractFootnotes( versionAbbreviation:str, verseHtml:str ) -> tuple[str,str,str]:
    """
    Given verseHtml that may contain a footnotes division,
        separate off the footnotes.

    If there's also cross-references, they won't be split off separately.
        (If they occur after the footnotes, then they'll be included with the footnotes.)
    """
    return _rustDo_handleAndExtractFootnotes( versionAbbreviation, verseHtml )
# end of createParallelVersePages.handleAndExtractFootnotes


WORD_LINK_START_REGEX = re.compile( r'<a title="[^"]*" href="[^"]*ref/(?:GrkWrd|HebWrd)/[^"]*"(?: class="[^"]*")?>' )
MSB_DIFFERENCE_HILITE_START = '<span title="Word (or format) different in MSB" class="hilite">'
SAME_AS_BSB_HTML = '(Same as <small>BSB</small> above)'

def _stripWordLinks( where:str, html:str ) -> tuple[str,list[int],list[tuple[int,int,int,int]]]:
    """
    Remove the Greek/Hebrew word-link anchors (but not their contents) from the html.

    Returns the stripped html,
        a list mapping each stripped index to its index in the original html,
        and a list of (openStart, contentStart, contentEnd, closeEnd) for each word link.
    """
    links:list[tuple[int,int,int,int]] = []
    lastCloseEnd = 0
    for match in WORD_LINK_START_REGEX.finditer( html ):
        assert match.start() >= lastCloseEnd, f"Nested word link at {where} {match.start()} in {html=}"
        closeIx = html.find( '</a>', match.end() )
        assert closeIx != -1, f"Unclosed word link at {where} {match.start()} in {html=}"
        lastCloseEnd = closeIx + 4
        links.append( (match.start(), match.end(), closeIx, lastCloseEnd) )

    indexMap:list[int] = []
    pos = 0
    for openStart, contentStart, contentEnd, closeEnd in links:
        indexMap.extend( range( pos, openStart ) )
        indexMap.extend( range( contentStart, contentEnd ) )
        pos = closeEnd
    indexMap.extend( range( pos, len(html) ) )
    return ''.join( html[ix] for ix in indexMap ), indexMap, links
# end of html._stripWordLinks

def stripWordLinks( html:str ) -> str:
    """
    Remove the Greek/Hebrew word-link anchors (but not their contents) from the html.
    """
    return _stripWordLinks( 'stripWordLinks', html )[0]
# end of html.stripWordLinks


def compareMSBWithBSB( where:str, MSBHtml:str, BSBHtml:str ) -> str:
    """
    Compare the MSB verse html with the BSB verse html, ignoring the Greek/Hebrew word links
        (because the two versions get links on different words,
            e.g., the MT and SR word orders differ, so some MSB words can't be matched to the word table).

    If the verse texts are the same, returns SAME_AS_BSB_HTML.
    Otherwise returns the MSB html, with the first different word (before any footnote caller) highlighted.
        If that word is (partly) inside word links, the highlight span encloses those entire links.
    """
    strippedMSB, indexMap, links = _stripWordLinks( f'{where} MSB', MSBHtml )
    strippedBSB = _stripWordLinks( f'{where} BSB', BSBHtml )[0]
    if strippedMSB.replace( 'MSB', '' ) == strippedBSB.replace( 'BSB', '' ):
        return SAME_AS_BSB_HTML

    # MSB is different -- try to find the first difference (that's not inside a tag or footnote caller)
    fnCallerIx = strippedMSB.find( '<span class="fnCaller">' )
    stopIx = fnCallerIx if fnCallerIx != -1 else len(strippedMSB)
    insideTag = 0
    for diffIx in range( stopIx ):
        msbChar = strippedMSB[diffIx]
        if msbChar == '<': insideTag += 1
        elif msbChar == '>': insideTag -= 1
        if not insideTag and msbChar != '>' \
        and (diffIx >= len(strippedBSB) or msbChar != strippedBSB[diffIx]):
            break
    else: return MSBHtml # No difference found that we can highlight

    # Find the whole word containing the difference
    #   Any whitespace separates words, e.g., the '\n' before a '<br>' must never be highlighted
    #       (callers like createVerseListPages need to find '\n<br>' to remove the line break)
    def skipToWord( ix:int ) -> int:
        """Skip over any whitespace and whole tags (e.g., '</span>\\n<br>\\u2003') to the next word."""
        while ix < stopIx:
            if strippedMSB[ix].isspace(): ix += 1
            elif strippedMSB[ix] == '<':
                closeIx = strippedMSB.find( '>', ix )
                if closeIx == -1 or closeIx >= stopIx: break
                ix = closeIx + 1
            else: break
        return ix
    def findWordEnd( ix:int ) -> int:
        while ix < stopIx and not strippedMSB[ix].isspace() and strippedMSB[ix] != '<': ix += 1
        return ix

    start = diffIx
    if strippedMSB[diffIx].isspace() \
    and not (diffIx < len(strippedBSB) and strippedBSB[diffIx].isalnum()):
        # BSB's word ended here too, so it's the following MSB word that's extra/different
        start = skipToWord( start )
    else: # back up to the start of this word (e.g., if BSB's word continues, like 'road' vs 'roads')
        while start > 0 and not strippedMSB[start-1].isspace() and strippedMSB[start-1] != '>': start -= 1
    end = findWordEnd( max( diffIx, start ) )
    if end == start: # the difference is whitespace but there's no word before it
        start = skipToWord( start )
        end = findWordEnd( start )
        if end == start: return MSBHtml # Nothing we can highlight

    # Map back to the original html, and expand to enclose any partially included word links
    originalStart, originalEnd = indexMap[start], indexMap[end-1] + 1
    for openStart, contentStart, contentEnd, closeEnd in links:
        if contentStart <= originalStart < contentEnd: originalStart = openStart
        if contentStart < originalEnd <= contentEnd: originalEnd = closeEnd
    return f'{MSBHtml[:originalStart]}{MSB_DIFFERENCE_HILITE_START}{MSBHtml[originalStart:originalEnd]}</span>{MSBHtml[originalEnd:]}'
# end of html.compareMSBWithBSB



def briefDemo() -> None:
    """
    Main program to handle command line parameters and then run what they want.
    """
    BibleOrgSysGlobals.introduceProgram( __name__, PROGRAM_NAME_VERSION, LAST_MODIFIED_DATE )

    # Demo the html object
    pass
# end of html.briefDemo

def fullDemo() -> None:
    """
    Full demo to check class is working
    """
    BibleOrgSysGlobals.introduceProgram( __name__, PROGRAM_NAME_VERSION, LAST_MODIFIED_DATE )

    # Demo the html object
    pass
# end of html.fullDemo

if __name__ == '__main__':
    from multiprocessing import freeze_support
    freeze_support() # Multiprocessing support for frozen Windows executables

    # Configure basic Bible Organisational System (BOS) set-up
    parser = BibleOrgSysGlobals.setup( SHORT_PROGRAM_NAME, PROGRAM_VERSION, LAST_MODIFIED_DATE )
    BibleOrgSysGlobals.addStandardOptionsAndProcess( parser )

    fullDemo()

    BibleOrgSysGlobals.closedown( PROGRAM_NAME, PROGRAM_VERSION )
# end of html.py
