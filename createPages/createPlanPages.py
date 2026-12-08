#!/usr/bin/env -S uv run
# -\*- coding: utf-8 -\*-
# SPDX-FileCopyrightText: © 2026 Robert Hunt <Freely.Given.org+OBD@gmail.com>
# SPDX-License-Identifier: CC0-1.0
#
# createPlanPages.py
#
# Module handling OpenBibleData createPlanPages functions
#
# Copyright (C) 2026 Robert Hunt
# Author: Robert Hunt <Freely.Given.org+OBD@gmail.com>
# This source code is marked with CC0 1.0 Universal.
#    To view a copy of this license, visit http://creativecommons.org

"""
Module handling createPlanPages functions.

Creates the pln/ pages from the 365-day reading plans in ../datasets/readingPlans/:
    index.htm                   describes the plans
    {Plan}.htm                  one table (day number and linked readings) for each plan
    My.htm                      lets a reader choose a plan and start date (kept in their browser's localStorage)
                                    and then shows each day's readings
    {plan}Plan.js               the data for each plan used by My.htm
    readingPlan.js              the script for My.htm (copied from this folder)

Each reading links to the OET section page where it starts,
    and each OET-RV section heading in the reading links to its own section page.
Readings in books that weren't built (e.g., in TEST mode) are shown without links.

CHANGELOG:
    2026-12-08 First version with four plan tables and a ‘My plan’ page.
"""
from csv import DictReader
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from statistics import median
from xml.sax.saxutils import escape as _xmlEscape

import BibleOrgSys.BibleOrgSysGlobals as BibleOrgSysGlobals
from BibleOrgSys.BibleOrgSysGlobals import fnPrint, vPrint, dPrint

from settings import State
from html import makeTop, makeBottom, checkHtml
from referencePassages import passageContextHref
from openbibledata_rust import getOETBookName


LAST_MODIFIED_DATE = '2026-12-08' # by RJH
SHORT_PROGRAM_NAME = "createPlanPages"
PROGRAM_NAME = "OpenBibleData createPlanPages functions"
PROGRAM_VERSION = '0.11'
PROGRAM_NAME_VERSION = f'{SHORT_PROGRAM_NAME} v{PROGRAM_VERSION}'

DEBUGGING_THIS_MODULE = False

NEWLINE = '\n'

PLANS_FOLDER = Path( '../datasets/readingPlans/' )
SCRIPT_FILEPATH = Path(__file__).with_name( 'readingPlan.js' )
STORAGE_KEY = 'obd-reading-plan' # Also in readingPlan.js
WORDS_PER_MINUTE = 200 # Rough silent reading speed for estimating reading times

# key, page filename, TSV filename, title, description
PLANS = (
    ('traditional', 'Traditional.htm', 'traditionalPlan.tsv', 'Traditional reading plan',
        'Each day has a reading from the Hebrew scriptures (Old Testament), the Messianic update (New Testament), Songs/Psalms, and Proverbs—reading through the 66 books in the traditional English Protestant order.'),
    ('chronological', 'Chronological.htm', 'chronologicalPlan.tsv', 'Chronological reading plan',
        'The 66 books in rough chronological order (starting with creation), with the gospels read as a harmony and duplicated accounts dropped.'),
    ('traditionalExplorer', 'TraditionalExplorer.htm', 'traditionalExplorerPlan.tsv', 'Traditional explorer reading plan',
        'Like the traditional plan, but also including the deuterocanonical books and Laodiceans, so the daily readings are longer.'),
    ('chronologicalExplorer', 'ChronologicalExplorer.htm', 'chronologicalExplorerPlan.tsv', 'Chronological explorer reading plan',
        'Like the chronological plan, but with the deuterocanonical books and Laodiceans placed into the story, so the daily readings are longer.'),
    )
NUM_DAYS = 365
TRACK_LABELS = ('OT', 'NT', 'Psalms', 'Proverbs') # Chronological plans just have reading numbers instead
REFERENCE_REGEX = re.compile( r'([A-Z0-9]{3})_(\d+):(\d+)(?:-(?:(\d+):)?(\d+))?$' )


def escape( text:str ) -> str:
    """
    Escape text for HTML content or a double-quoted attribute.
    """
    return _xmlEscape( text, {'"':'&quot;'} )


def parsePlanReference( reference:str ) -> tuple[str,int,int,int,int]:
    """
    Convert a plan reference like 'GEN_1:1-2:3' or 'PSA_23:1-6' or 'PRO_3:5'
        to (BBB, startC, startV, endC, endV).
    """
    match = REFERENCE_REGEX.match( reference )
    if match is None: raise ValueError( f"Unexpected reading plan reference: '{reference}'" )
    BBB, startC, startV, endC, endV = match.groups()
    startC, startV = int(startC), int(startV)
    endC = int(endC) if endC else startC
    endV = int(endV) if endV else startV
    if (endC,endV) < (startC,startV): raise ValueError( f"Reading plan reference goes backwards: '{reference}'" )
    return BBB, startC, startV, endC, endV
# end of createPlanPages.parsePlanReference


def bookDisplayName( BBB:str ) -> str:
    """
    Returns the OET book name, e.g., 'Yohan (John)' (rather than 'Yohan/(John)').
    """
    return getOETBookName( BBB ).replace( '/(', ' (' )
# end of createPlanPages.bookDisplayName


def referenceDisplayText( BBB:str, startC:int, startV:int, endC:int, endV:int ) -> str:
    """
    Returns something like 'Genesis 1:1–2:3' or 'Songs (Psalms) 23:1–6'.
    """
    if (startC,startV) == (endC,endV): cvText = f'{startC}:{startV}'
    elif startC == endC: cvText = f'{startC}:{startV}–{endV}'
    else: cvText = f'{startC}:{startV}–{endC}:{endV}'
    return f'{bookDisplayName(BBB)} {cvText}'
# end of createPlanPages.referenceDisplayText


def loadPlan( tsvFilepath:Path ) -> list[list[dict]]:
    """
    Load a reading plan TSV file and return a list of 365 days,
        each being a list of readings (dicts with 'track', 'BBB', 'startC', … 'words', 'sections').
    """
    days = [[] for _d in range(NUM_DAYS)]
    with open( tsvFilepath, 'rt', encoding='utf-8' ) as tsvFile:
        for lineNumber,row in enumerate( DictReader( tsvFile, delimiter='\t' ), start=2 ):
            try:
                day = int( row['Day'] )
                if not 1 <= day <= NUM_DAYS: raise ValueError( f"Bad day number {day}" )
                BBB, startC, startV, endC, endV = parsePlanReference( row['Reference'] )
                track = row['Reading']
                if track not in TRACK_LABELS and not track.isdigit(): raise ValueError( f"Unexpected reading '{track}'" )
                days[day-1].append( {'track':track if track in TRACK_LABELS else '',
                                     'reference':row['Reference'], 'BBB':BBB,
                                     'startC':startC, 'startV':startV, 'endC':endC, 'endV':endV,
                                     'words':int(row['Words']),
                                     'sections':[s for s in row['Sections'].split(' / ') if s]} )
            except (KeyError, ValueError, TypeError) as err:
                raise ValueError( f"{tsvFilepath} line {lineNumber}: {err}" ) from err
    for dayIndex,readings in enumerate( days ):
        if not readings: raise ValueError( f"{tsvFilepath} has no readings for day {dayIndex+1}" )
    return days
# end of createPlanPages.loadPlan


def _leadingInt( text ) -> int|None:
    match = re.match( r'-?\d+', str(text) )
    return int(match.group()) if match else None


def readingLinks( level:int, reading:dict, state:State ) -> tuple[str|None,list[tuple[str,str|None,bool]]]:
    """
    Find the links for one reading.

    Returns the href for the start of the reading (or None if that book wasn't built),
        and a list of (sectionHeading, href, partFlag) for the OET-RV sections in the reading.
    If the book wasn't built, the section headings come from the plan file and have no hrefs.
    """
    BBB = reading['BBB']
    startCV, endCV = (reading['startC'],reading['startV']), (reading['endC'],reading['endV'])
    startHref = passageContextHref( level, (BBB,str(startCV[0]),str(startCV[1])), 'OET', state )
    sectionsList = getattr( state, 'sectionsListsForSections', {} ).get( 'OET-RV', {} ).get( BBB, () )
    if startHref is None or not sectionsList:
        sections = []
        for sectionText in reading['sections']:
            partFlag = sectionText.endswith( ' (part)' )
            sections.append( (sectionText.removesuffix(' (part)').replace("'",'’'), None, partFlag) ) # Match the OET section names
        return startHref, sections

    sections = []
    for sectionEntry in sectionsList:
        sectionStartC, sectionStartV, sectionEndC, sectionEndV, sectionName, sectionFilename = \
                sectionEntry[1], sectionEntry[2], sectionEntry[3], sectionEntry[4], sectionEntry[5], sectionEntry[-1]
        sectionStartCV = (_leadingInt(sectionStartC), _leadingInt(sectionStartV))
        sectionEndCV = (_leadingInt(sectionEndC), _leadingInt(sectionEndV))
        if None in sectionStartCV or None in sectionEndCV or sectionStartCV[0] < 1: continue # e.g., book introduction
        if sectionEndCV < startCV or sectionStartCV > endCV: continue # This section doesn't overlap our reading
        heading = re.sub( r'<[^>]+>', '', sectionName ).strip() # Just in case there's any formatting left
        startsBefore = sectionStartCV < startCV
        partFlag = startsBefore or sectionEndCV > endCV
        href = startHref if startsBefore else f"{'../'*level}OET/bySec/{sectionFilename}#Top"
        sections.append( (heading, href, partFlag) )
    return startHref, sections
# end of createPlanPages.readingLinks


def makePlanData( level:int, days:list[list[dict]], state:State ) -> list[list[list]]:
    """
    Returns a JSON-able list (for the days) of lists (for the readings) of
        [track, referenceText, href, [[sectionHeading, href, partFlag], …], words]
    """
    planData = []
    for readings in days:
        dayData = []
        for reading in readings:
            startHref, sections = readingLinks( level, reading, state )
            dayData.append( [reading['track'],
                             referenceDisplayText( reading['BBB'], reading['startC'], reading['startV'], reading['endC'], reading['endV'] ),
                             startHref,
                             [[heading, href, 1 if partFlag else 0] for heading,href,partFlag in sections],
                             reading['words']] )
        planData.append( dayData )
    return planData
# end of createPlanPages.makePlanData


def readingTimeText( words:int ) -> str:
    """
    Returns something like '2,010 words (about 10 minutes)'.
    """
    minutes = max( 1, round( words / WORDS_PER_MINUTE ) )
    return f"{words:,} words (about {minutes} minute{'' if minutes==1 else 's'})"


def readingHtml( readingData:list ) -> str:
    """
    Returns the HTML for one reading in a plan table cell.
    """
    track, referenceText, href, sections, _words = readingData
    trackHtml = f'<span class="plnTrk">{escape(track)}</span> ' if track else ''
    referenceHtml = f'<a href="{href}">{escape(referenceText)}</a>' if href else escape(referenceText)
    sectionHtmls = []
    for heading,sectionHref,partFlag in sections:
        headingHtml = f'<a href="{sectionHref}">{escape(heading)}</a>' if sectionHref else escape(heading)
        sectionHtmls.append( f'''{headingHtml}{' <small>(part)</small>' if partFlag else ''}''' )
    sectionsHtml = f''' <span class="plnSecs">{' · '.join(sectionHtmls)}</span>''' if sectionHtmls else ''
    return f'<p class="plnRdg">{trackHtml}<b>{referenceHtml}</b>{sectionsHtml}</p>'
# end of createPlanPages.readingHtml


def makePlanTableHtml( planData:list[list[list]] ) -> str:
    """
    Returns the HTML table for a reading plan.
    """
    rowHtmls = []
    for dayIndex,dayData in enumerate( planData ):
        dayNumber = dayIndex + 1
        words = sum( readingData[4] for readingData in dayData )
        rowHtmls.append( f'''<tr id="D{dayNumber}"><td class="plnDay">{dayNumber}</td><td class="plnRdgs">{''.join(readingHtml(readingData) for readingData in dayData)}</td><td class="plnWords">{words:,}</td></tr>''' )
    return f'''<table class="plan">
<thead><tr><th>Day</th><th>Readings</th><th>Words</th></tr></thead>
<tbody>
{NEWLINE.join(rowHtmls)}
</tbody>
</table>'''
# end of createPlanPages.makePlanTableHtml


def _fileVersion( contents:str|bytes ) -> str:
    """
    Changing a script or data file must change its URL, or the CDN serves the previous one for hours.
    """
    return sha256( contents.encode('utf-8') if isinstance(contents,str) else contents ).hexdigest()[:12]


def _writePage( filepath:Path, html:str, where:str ) -> None:
    assert checkHtml( where, html )
    assert not filepath.is_file(), f"Shouldn't be overwriting {filepath}"
    with open( filepath, 'wt', encoding='utf-8' ) as htmlFile:
        htmlFile.write( html )
    vPrint( 'Verbose', DEBUGGING_THIS_MODULE, f"        {len(html):,} characters written to {filepath}" )


def _logoHtml( level:int ) -> tuple[str,str]:
    return (f'''<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img class="OETWideLogo" src="{'../'*level}oet-logo-wide.png" alt="OET wide logo"></a>''',
            f'''<a title="Go to OET main site" href="https://OpenEnglishTranslation.Bible"><img src="{'../'*level}OET-LogoMark-RGB-FullColor.png" alt="OET logo mark" height="15" style="float:right; margin-left:10px;"></a>''')


def createPlanPages( level:int, folder:Path, state:State ) -> bool:
    """
    Create the reading plan pages in folder (normally pln/).
    """
    fnPrint( DEBUGGING_THIS_MODULE, f"createPlanPages( {level}, {folder}, … )" )
    assert level == 1
    vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"\ncreatePlanPages( {level}, {folder} with {state.booksToLoad['OET']} )" )
    try: os.makedirs( folder )
    except FileExistsError: pass # it was already there
    topLogoHtml, bottomLogoHtml = _logoHtml( level )

    planInfos = {}
    for planKey,pageFilename,tsvFilename,title,description in PLANS:
        days = loadPlan( PLANS_FOLDER.joinpath( tsvFilename ) )
        planData = makePlanData( level, days, state )
        dailyWords = [sum(readingData[4] for readingData in dayData) for dayData in planData]
        medianWords = round( median( dailyWords ) )

        # Write the data file used by My.htm
        dataFilename = f'{planKey}Plan.js'
        dataJS = f'''// Created by {PROGRAM_NAME_VERSION} from {tsvFilename} for My.htm (marked with CC0 1.0 Universal).
(window.OBD_READING_PLANS = window.OBD_READING_PLANS || {{}})[{json.dumps(planKey)}] = {json.dumps(planData, ensure_ascii=False, separators=(',',':'))};
'''
        with open( folder.joinpath( dataFilename ), 'wt', encoding='utf-8' ) as dataFile:
            dataFile.write( dataJS )
        planInfos[planKey] = {'title':title, 'page':pageFilename, 'description':description,
                              'src':f'{dataFilename}?v={_fileVersion(dataJS)}', 'medianWords':medianWords}

        # Write the table page for this plan
        jumpLinks = ' '.join( f'<a href="#D{dayNumber}">{dayNumber}</a>' for dayNumber in (1,)+tuple(range(25,NUM_DAYS+1,25)) )
        top = makeTop( level, None, 'readingPlan', None, state, metadata=(title,
                f'{description} A 365-day Bible reading plan based on Open English Translation (OET) sections.') )
        planHtml = f'''{top}{topLogoHtml}
<h1 id="Top">{escape(title)}</h1>
<p>{escape(description)} The median day has {readingTimeText(medianWords)}. See <a href="index.htm">all the reading plans</a>, or <a href="My.htm">choose a plan and see today’s readings</a>.</p>
<p class="plnJump">Go to day: {jumpLinks}</p>
{makePlanTableHtml( planData )}
<p class="note">Each reading links to the OET section where it starts, and each OET Readers’ Version section heading links to that section. ‘(part)’ marks a section that’s not read completely on that day.</p>
{bottomLogoHtml}
{makeBottom( level, None, 'readingPlan' )}'''
        _writePage( folder.joinpath( pageFilename ), planHtml, f'readingPlan {planKey}' )

    # Copy across the script for My.htm
    scriptBytes = SCRIPT_FILEPATH.read_bytes()
    with open( folder.joinpath( SCRIPT_FILEPATH.name ), 'wb' ) as scriptFile:
        scriptFile.write( scriptBytes )

    # Create My.htm
    plansJSON = escape( json.dumps( {planKey:{'title':info['title'],'page':info['page'],'src':info['src']} for planKey,info in planInfos.items()},
                                    ensure_ascii=False, separators=(',',':') ) )
    planChoices = NEWLINE.join( f'''<label class="plnChoice"><input type="radio" name="plan" value="{planKey}"> <b>{escape(info['title'])}</b>: {escape(info['description'])} <small>(about {info['medianWords']:,} words a day)</small></label>'''
                                for planKey,info in planInfos.items() )
    noScriptLinks = ', '.join( f'''<a href="{info['page']}">{escape(info['title'])}</a>''' for info in planInfos.values() )
    top = makeTop( level, None, 'readingPlan', None, state, metadata=('My Bible reading plan',
            'Choose a 365-day Bible reading plan and a start date, and see each day’s Open English Translation (OET) readings.') )
    myHtml = f'''{top}{topLogoHtml}
<h1 id="Top">My Bible reading plan</h1>
<noscript><p class="note">This page needs JavaScript. You can still use the reading plan tables: {noScriptLinks}.</p></noscript>
<div id="myPlan" class="myPlan" data-plans="{plansJSON}" data-storage-key="{STORAGE_KEY}">
<div id="planToday" class="plnToday" hidden></div>
<details id="planSettings" class="plnSettings">
<summary>Choose a plan and a start date</summary>
<form id="planForm">
<fieldset><legend>Reading plan</legend>
{planChoices}
</fieldset>
<fieldset><legend>Start</legend>
<label class="plnChoice"><input type="radio" name="mode" value="start" checked> Start at day 1 on <input type="date" id="planStartDate" name="startDate"></label>
<label class="plnChoice"><input type="radio" name="mode" value="calendar"> Follow the calendar (day 1 is 1 January, and 29 February repeats the readings for 28 February)</label>
</fieldset>
<p><button type="submit">Save</button> <button type="button" id="planForget">Forget my plan</button></p>
<p class="note">Your choice is only saved in this web browser on this device (not sent to us), so you’ll need to choose again on another device or browser.</p>
</form>
</details>
</div>
<p><a href="index.htm">About the reading plans</a></p>
<script src="{SCRIPT_FILEPATH.name}?v={_fileVersion(scriptBytes)}"></script>
{bottomLogoHtml}
{makeBottom( level, None, 'readingPlan' )}'''
    _writePage( folder.joinpath( 'My.htm' ), myHtml, 'readingPlan My' )

    # Create the index page
    planListHtml = NEWLINE.join( f'''<li><a href="{info['page']}"><b>{escape(info['title'])}</b></a>: {escape(info['description'])} The median day has {readingTimeText(info['medianWords'])}.</li>'''
                                 for info in planInfos.values() )
    top = makeTop( level, None, 'readingPlansIndex', None, state, metadata=('Bible reading plans',
            'Four 365-day Bible reading plans (traditional and chronological, with or without the deuterocanonical books) based on Open English Translation (OET) sections rather than chapters.') )
    indexHtml = f'''{top}{topLogoHtml}
<h1 id="Top">Bible reading plans</h1>
<p>These 365-day Bible reading plans are based on the sections of the <em>Open English Translation Readers’ Version</em> rather than on chapter breaks (which are not always very logical). So, wherever possible, each day’s reading starts at an OET section heading, and no reading ever stops in the middle of a sentence.</p>
<ul class="plnList">
{planListHtml}
</ul>
<p><a href="My.htm"><b>My reading plan</b></a>: choose one of these plans and a start date, and then this page shows you the readings for each day.</p>
<p>The ‘explorer’ plans include the deuterocanonical (DC) books which are found in some Bibles but not others. The chronological plans only follow a <b>rough</b> chronological order, aiming to help readers follow the big story rather than to give a scholarly chronology.</p>
<p class="note">The plans are also available as <a href="https://github.com/Freely-Given-org/OpenBibleData/tree/main/datasets/readingPlans">TSV datasets</a> (marked with CC0 1.0 Universal) along with more details of how they were made. Like the OET itself, they’re still being developed, and they’ll change slightly as the OET section headings are revised.</p>
{bottomLogoHtml}
{makeBottom( level, None, 'readingPlansIndex' )}'''
    _writePage( folder.joinpath( 'index.htm' ), indexHtml, 'readingPlansIndex' )

    vPrint( 'Quiet', DEBUGGING_THIS_MODULE, f"  Created {len(PLANS)} reading plan pages (plus index and My plan pages) in {folder}/." )
    return True
# end of createPlanPages.createPlanPages


def briefDemo() -> None:
    """
    Brief demo to check functions are working.
    """
    BibleOrgSysGlobals.introduceProgram( __name__, PROGRAM_NAME_VERSION, LAST_MODIFIED_DATE )
    for planKey,_pageFilename,tsvFilename,_title,_description in PLANS:
        days = loadPlan( PLANS_FOLDER.joinpath( tsvFilename ) )
        print( f"{planKey}: {sum(len(readings) for readings in days):,} readings, day 1 = {[r['reference'] for r in days[0]]}" )
# end of createPlanPages.briefDemo

def fullDemo() -> None:
    """
    Full demo to check class is working
    """
    briefDemo()
# end of createPlanPages.fullDemo

if __name__ == '__main__':
    from multiprocessing import freeze_support
    freeze_support() # Multiprocessing support for frozen Windows executables

    # Configure basic Bible Organisational System (BOS) set-up
    parser = BibleOrgSysGlobals.setup( SHORT_PROGRAM_NAME, PROGRAM_VERSION, LAST_MODIFIED_DATE )
    BibleOrgSysGlobals.addStandardOptionsAndProcess( parser )

    fullDemo()

    BibleOrgSysGlobals.closedown( PROGRAM_NAME, PROGRAM_VERSION )
# end of createPlanPages.py
