#!/usr/bin/env -S uv run
# -\*- coding: utf-8 -\*-
# SPDX-FileCopyrightText: © 2026 Robert Hunt <Freely.Given.org+OBD@gmail.com>
# SPDX-License-Identifier: CC0-1.0
#
# createReadingPlans.py
#
# Create 365-day Bible reading plans based on OET-RV sections
#
# Copyright (C) 2026 Robert Hunt
# Author: Robert Hunt <Freely.Given.org+OBD@gmail.com>
# Both this source code and the generated datasets are marked with CC0 1.0 Universal.
#    To view a copy of this license, visit http://creativecommons.org

"""
Create four 365-day Bible reading plans based on OET-RV sections:

    traditionalPlan.tsv             OT, NT, Psalms and Proverbs readings every day (66 books)
    chronologicalPlan.tsv           The 66 books in rough chronological order (from chronologicalOrder.tsv)
    traditionalExplorerPlan.tsv     As traditionalPlan but also with the DC books including LAO
    chronologicalExplorerPlan.tsv   As chronologicalPlan but also with the DC books including LAO

Each reading (or track) is divided into 365 days by dynamic programming which balances the
    number of words read each day against stopping at a good place
    (preferably the start of an OET-RV section, else a paragraph break, else a sentence end).
We never stop in the middle of a sentence.

The order (and deliberately dropped duplicate passages) for the chronological plans are
    in the hand-edited chronologicalOrder.tsv.
The passages of Greek Esther, Greek Daniel and 1 Esdras (Greek Ezra) that duplicate other books
    are listed in explorerDCOmissions.tsv (used by both explorer plans).

Run with no parameters to recreate all four plans (from this folder or any other):
    uv run createReadingPlans.py

CHANGELOG:
    2026-12-08 First version.
"""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from csv import reader as csvReader
from dataclasses import dataclass
from pathlib import Path
import re
import sys

from oetRVSource import loadBook, BREAK_NONE, BREAK_SENTENCE, BREAK_PARAGRAPH, BREAK_SECTION, BREAK_BOOK, BREAK_NAMES


THIS_FOLDER = Path(__file__).resolve().parent
NUM_DAYS = 365

OT_BOOKS = ['GEN','EXO','LEV','NUM','DEU','JOS','JDG','RUT','SA1','SA2','KI1','KI2','CH1','CH2','EZR','NEH','EST',
            'JOB','PSA','PRO','ECC','SNG','ISA','JER','LAM','EZE','DAN',
            'HOS','JOL','AMO','OBA','JNA','MIC','NAH','HAB','ZEP','HAG','ZEC','MAL']
NT_BOOKS = ['MAT','MRK','LUK','JHN','ACT','ROM','CO1','CO2','GAL','EPH','PHP','COL','TH1','TH2','TI1','TI2','TIT','PHM',
            'HEB','JAM','PE1','PE2','JN1','JN2','JN3','JDE','REV']
# Same order as OET_RV_DC_BOOK_LIST in createPages/settings.py (except that PS2 and LAO are handled separately)
DC_OT_BOOKS = ['TOB','JDT','ESG','WIS','SIR','BAR','MA1','MA2','MA3','MA4','MAN','GES','LES','DNG']
assert len(OT_BOOKS)==39 and len(NT_BOOKS)==27 and len(set(OT_BOOKS+NT_BOOKS+DC_OT_BOOKS))==39+27+14

CHRONOLOGICAL_ORDER_FILENAME = 'chronologicalOrder.tsv'
EXPLORER_DC_OMISSIONS_FILENAME = 'explorerDCOmissions.tsv'
PLAN_COLUMN_HEADERS = ['Day','Reading','Reference','Verses','Words','Sections']

# How much we dislike stopping at each kind of break, compared with unbalanced daily reading lengths
BALANCE_WEIGHT = 4.0 # Multiplies the square of the fractional deviation from the target words per day
DEFAULT_PENALTIES = { BREAK_BOOK:0.0, BREAK_SECTION:0.0, BREAK_PARAGRAPH:1.0, BREAK_SENTENCE:2.5 }
PROVERBS_PENALTIES = { BREAK_BOOK:0.0, BREAK_SECTION:0.0, BREAK_PARAGRAPH:0.0, BREAK_SENTENCE:0.1 } # Mostly one-sentence proverbs anyway
PSALMS_MIXING_PENALTY = 3.0 # Discourages a day like 'PSA_137:7-138:3' (part of one psalm plus part of the next)


@dataclass(frozen=True)
class Passage:
    BBB: str
    start: int # Index into the loadBook() list of verses
    end: int   # One past the last verse

    def indices( self ) -> range:
        return range( self.start, self.end )


REFERENCE_REGEX = re.compile( r'^([A-Z0-9]{3})(?:_(\d+)(?::(\d+))?(?:-(\d+)(?::(\d+))?)?)?$' )

def parseReference( referenceString:str ) -> Passage:
    """
    Convert a reference string into a Passage.

    Accepts 'BBB', 'BBB_C', 'BBB_C-C2', 'BBB_C:V', 'BBB_C:V-V2', 'BBB_C:V-C2:V2'.
    """
    match = REFERENCE_REGEX.match( referenceString.strip() )
    if not match: raise ValueError( f"Unable to understand reference '{referenceString}'" )
    BBB, C1, V1, X, V2 = match.groups()
    verses = loadBook( BBB )
    def find( C:int, V:int|None, wantLast:bool ) -> int:
        candidates = [n for n,verse in enumerate(verses) if verse.C==C and (V is None or verse.V<=V<=verse.lastV)]
        if not candidates: raise ValueError( f"Can't find OET-RV {BBB} {C}:{V if V is not None else '*'} (from '{referenceString}')" )
        return candidates[-1] if wantLast else candidates[0]
    if C1 is None: return Passage( BBB, 0, len(verses) )
    C1 = int(C1)
    if V1 is None: # Whole chapter(s)
        lastC = int(X) if X is not None else C1
        if V2 is not None: raise ValueError( f"Unexpected reference form '{referenceString}'" )
        return Passage( BBB, find(C1,None,False), find(lastC,None,True)+1 )
    V1 = int(V1)
    if X is None: lastC, lastV = C1, V1 # Single verse
    elif V2 is None: lastC, lastV = C1, int(X) # BBB_C:V-V2
    else: lastC, lastV = int(X), int(V2)
    startIndex, endIndex = find(C1,V1,False), find(lastC,lastV,True)+1
    if endIndex <= startIndex: raise ValueError( f"Reference '{referenceString}' goes backwards" )
    return Passage( BBB, startIndex, endIndex )


def formatPassage( passage:Passage ) -> str:
    """
    Convert a Passage back to a reference string, e.g., 'GEN_1:1-2:3' or 'PSA_23:1-6'.
    """
    verses = loadBook( passage.BBB )
    first, last = verses[passage.start], verses[passage.end-1]
    if first.C==last.C and first.V==last.lastV: return f'{passage.BBB}_{first.C}:{first.V}'
    if first.C==last.C: return f'{passage.BBB}_{first.C}:{first.V}-{last.lastV}'
    return f'{passage.BBB}_{first.C}:{first.V}-{last.C}:{last.lastV}'


def readTSV( filename:str ) -> list[tuple[int,list[str]]]:
    """
    Read a TSV file, skipping blank lines and lines starting with #, and the header line.

    Returns a list of (lineNumber, fields).
    """
    result = []
    with open( THIS_FOLDER.joinpath( filename ), 'rt', encoding='utf-8', newline='' ) as tsvFile:
        for lineNumber, fields in enumerate( csvReader( tsvFile, delimiter='\t', quoting=3 ), start=1 ):
            if not fields or not ''.join(fields).strip() or fields[0].startswith('#'): continue
            result.append( (lineNumber, fields) )
    return result[1:] # Skip the header line


def loadExplorerDCOmissions() -> list[Passage]:
    """
    Load the list of DC passages which duplicate protocanonical text (so are omitted in the explorer plans).
    """
    omissions = []
    for lineNumber, fields in readTSV( EXPLORER_DC_OMISSIONS_FILENAME ):
        assert len(fields) >= 2, f"{EXPLORER_DC_OMISSIONS_FILENAME} line {lineNumber} needs Reference and Comment fields: {fields}"
        for referenceString in fields[0].split( ';' ):
            omissions.append( parseReference( referenceString ) )
    return omissions


@dataclass
class OrderEntry:
    action: str # 'read', 'drop' or 'newday'
    passages: list[Passage]
    lineNumber: int
    comment: str


def loadChronologicalOrder( explorerFlag:bool ) -> list[OrderEntry]:
    """
    Load the hand-edited chronological order file.

    Columns are Plans ('all', 'standard' (66-book plan only), or 'explorer'), Action ('read', 'drop' or 'newday'), Reference(s) (separated by semicolons), Comment
    """
    entries = []
    for lineNumber, fields in readTSV( CHRONOLOGICAL_ORDER_FILENAME ):
        fields += [''] * (4 - len(fields))
        plans, action, references, comment = (field.strip() for field in fields[:4])
        assert plans in ('all','standard','explorer'), f"{CHRONOLOGICAL_ORDER_FILENAME} line {lineNumber} has unexpected Plans field '{plans}'"
        assert action in ('read','drop','newday'), f"{CHRONOLOGICAL_ORDER_FILENAME} line {lineNumber} has unexpected Action field '{action}'"
        if plans=='explorer' and not explorerFlag or plans=='standard' and explorerFlag: continue
        try: passages = [parseReference(referenceString) for referenceString in references.split(';')] if references else []
        except ValueError as err: raise ValueError( f"{CHRONOLOGICAL_ORDER_FILENAME} line {lineNumber}: {err}" ) from err
        assert passages or action=='newday', f"{CHRONOLOGICAL_ORDER_FILENAME} line {lineNumber} has no references"
        entries.append( OrderEntry( action, passages, lineNumber, comment ) )
    return entries


def checkCoverage( books:list[str], readPassages:list[Passage], droppedPassages:list[Passage], planName:str ) -> list[str]:
    """
    Check that every verse of the given books is either read exactly once, or dropped exactly once.

    Returns a list of error messages (empty if all ok).
    """
    readCounts, dropCounts = defaultdict(Counter), defaultdict(Counter)
    for passage in readPassages: readCounts[passage.BBB].update( passage.indices() )
    for passage in droppedPassages: dropCounts[passage.BBB].update( passage.indices() )
    errors = []
    for BBB in books:
        verses = loadBook( BBB )
        problems = []
        for n,verse in enumerate( verses ):
            r, d = readCounts[BBB][n], dropCounts[BBB][n]
            if r==1 and d==0 or r==0 and d==1: continue
            problems.append( f"{verse.ref()} ({'never read' if r==0 and d==0 else f'read {r}x, dropped {d}x'})" )
        if problems:
            errors.append( f"{planName} {BBB} has {len(problems)} verse problem(s): {', '.join(problems[:12])}{' …' if len(problems)>12 else ''}" )
    for BBB in set(readCounts) | set(dropCounts):
        if BBB not in books: errors.append( f"{planName} unexpectedly uses book {BBB}" )
    return errors


@dataclass
class StreamItem:
    BBB: str
    index: int
    words: int
    quality: int # Break quality BEFORE this item in this stream


def makeStream( passages:list[Passage] ) -> list[StreamItem]:
    """
    Flatten a list of passages into a list of verses (stream items)
        each with the quality of a break just before it.

    The start of a passage that starts a section (or book) is a good place to stop
        but if it starts mid-section, it's only as good as its own break.
    """
    stream = []
    for passage in passages:
        verses = loadBook( passage.BBB )
        for n in passage.indices():
            quality = verses[n].breakBefore
            if n > passage.start and not verses[n-1].endsSentence():
                quality = BREAK_NONE # e.g., a section heading after a superscription like ECC 1:1 which ends with a colon
            if n == passage.start:
                if quality >= BREAK_SECTION: quality = BREAK_BOOK if not stream or stream[-1].BBB!=passage.BBB else BREAK_SECTION
                elif n>0 and not verses[n-1].endsSentence() and quality < BREAK_SENTENCE:
                    print( f"WARNING: Passage {formatPassage(passage)} starts in the middle of a sentence", file=sys.stderr )
            stream.append( StreamItem( passage.BBB, n, verses[n].words, quality ) )
        if not verses[passage.end-1].endsSentence() and passage.end < len(verses):
            print( f"WARNING: Passage {formatPassage(passage)} doesn't end at the end of a sentence: '…{verses[passage.end-1].text[-40:]}'", file=sys.stderr )
    return stream


def partitionStream( stream:list[StreamItem], numDays:int, penalties:dict[int,float], forcedBreaks:set[int]=frozenset(), mixingPenalty:float=0.0 ) -> list[int]:
    """
    Divide the stream into numDays days using dynamic programming.

    Minimises the sum of BALANCE_WEIGHT*((dayWords-target)/target)**2 plus a penalty for the type of break at the end of each day.
    Days may not span a forced break.
    If mixingPenalty is given, it's added for any day that contains the start of a section
        but itself starts or ends in the middle of a section (e.g., the end of one psalm and the start of the next).

    Returns a list of numDays+1 boundary positions (starting with 0 and ending with len(stream)).
    """
    n = len( stream )
    cum = [0]
    for item in stream: cum.append( cum[-1] + item.words )
    total = cum[-1]
    target = total / numDays
    minQuality = min( quality for quality in penalties )

    # Candidate break positions: paragraph breaks (or better), plus sentence ends inside long runs
    candidates = {0, n} | set(forcedBreaks)
    lastGood = 0
    for i in range( 1, n ):
        if stream[i].quality >= BREAK_PARAGRAPH: candidates.add( i ); lastGood = i
    if minQuality <= BREAK_SENTENCE: # Add sentence ends where paragraph breaks are too sparse
        goodOnes = sorted( candidates )
        for a, b in zip( goodOnes, goodOnes[1:] ):
            if cum[b] - cum[a] > 0.6 * target or penalties[BREAK_SENTENCE] < 0.5:
                candidates.update( i for i in range(a+1,b) if stream[i].quality >= BREAK_SENTENCE )
    candidates = sorted( candidates )
    candidateCum = [cum[i] for i in candidates]
    sectionCount = [0] # sectionCount[i] is the number of section (or book) starts at positions 1..i
    for i in range( 1, n+1 ):
        sectionCount.append( sectionCount[-1] + (1 if i < n and stream[i].quality >= BREAK_SECTION else 0) )
    def isSectionBreak( i:int ) -> bool:
        return i in (0,n) or stream[i].quality >= BREAK_SECTION
    nextForced = {} # For each candidate, the first forced break after it
    forcedSorted = sorted( forcedBreaks )
    for i in candidates:
        k = bisect_right( forcedSorted, i )
        nextForced[i] = forcedSorted[k] if k < len(forcedSorted) else n

    def penaltyAt( i:int ) -> float:
        if i == n or i in forcedBreaks: return 0.0
        return penalties.get( stream[i].quality, 99.0 )

    band = 4 * target
    INF = float('inf')
    previousCosts = {0: 0.0}
    backPointers:list[dict[int,int]] = []
    for day in range( 1, numDays+1 ):
        lo = bisect_left( candidateCum, day*target - band ) if day < numDays else len(candidates)-1
        hi = bisect_right( candidateCum, day*target + band ) if day < numDays else len(candidates)
        previousSorted = sorted( previousCosts )
        previousCumList = [cum[j] for j in previousSorted]
        costs, pointers = {}, {}
        for ci in range( lo, hi ):
            i = candidates[ci]
            if i == 0: continue
            # Possible previous boundaries j with sensible day lengths
            jLo = bisect_left( previousCumList, cum[i] - 3.5*target )
            jHi = bisect_right( previousCumList, cum[i] - 0.15*target )
            jRange = range( jLo, jHi ) if jHi > jLo else range( max(0,bisect_left(previousSorted,i)-1), bisect_left(previousSorted,i) )
            best, bestJ = INF, None
            for jj in jRange:
                j = previousSorted[jj]
                if j >= i or nextForced[j] < i: continue
                deviation = (cum[i] - cum[j] - target) / target
                cost = previousCosts[j] + BALANCE_WEIGHT*deviation*deviation + penaltyAt( i )
                if mixingPenalty and sectionCount[i-1] > sectionCount[j] and not (isSectionBreak(j) and isSectionBreak(i)):
                    cost += mixingPenalty
                if cost < best: best, bestJ = cost, j
            if bestJ is not None: costs[i], pointers[i] = best, bestJ
        if not costs: raise RuntimeError( f"Unable to partition stream at day {day}/{numDays} (no feasible breaks)" )
        previousCosts = costs
        backPointers.append( pointers )
    if n not in previousCosts: raise RuntimeError( "Unable to partition stream (couldn't reach the end)" )
    boundaries = [n]
    for pointers in reversed( backPointers ):
        boundaries.append( pointers[boundaries[-1]] )
    boundaries.reverse()
    assert boundaries[0]==0 and boundaries[-1]==n and len(boundaries)==numDays+1
    assert all( a<b for a,b in zip(boundaries,boundaries[1:]) )
    assert forcedBreaks <= set(boundaries)
    return boundaries


def runsInDay( stream:list[StreamItem], start:int, end:int ) -> list[Passage]:
    """
    Group the stream items of one day into contiguous passages.
    """
    runs = []
    for item in stream[start:end]:
        if runs and runs[-1].BBB==item.BBB and runs[-1].end==item.index:
            runs[-1] = Passage( item.BBB, runs[-1].start, item.index+1 )
        else: runs.append( Passage( item.BBB, item.index, item.index+1 ) )
    return runs


def describeSections( passage:Passage ) -> str:
    """
    List the OET-RV section headings for the passage, marking partial sections.
    """
    verses = loadBook( passage.BBB )
    headings = []
    # Find the start of the section containing the first verse
    sectionStart = passage.start
    while sectionStart > 0 and verses[sectionStart].breakBefore < BREAK_SECTION: sectionStart -= 1
    n = sectionStart
    while n < passage.end:
        sectionEnd = n + 1
        while sectionEnd < len(verses) and verses[sectionEnd].breakBefore < BREAK_SECTION: sectionEnd += 1
        heading = verses[n].sectionHeading or '(untitled)'
        partial = n < passage.start or sectionEnd > passage.end
        headings.append( f"{heading} (part)" if partial else heading )
        n = sectionEnd
    return ' / '.join( headings )


@dataclass
class Track:
    name: str # e.g., 'OT', or '' for a chronological plan
    stream: list[StreamItem]
    boundaries: list[int]


def writePlan( filename:str, tracks:list[Track] ) -> list[list[str]]:
    """
    Write the plan TSV file and return the rows (without the header).
    """
    rows = []
    for day in range( NUM_DAYS ):
        readingNumber = 0
        for track in tracks:
            for passage in runsInDay( track.stream, track.boundaries[day], track.boundaries[day+1] ):
                readingNumber += 1
                verses = loadBook( passage.BBB )[passage.start:passage.end]
                rows.append( [str(day+1), track.name or str(readingNumber), formatPassage(passage),
                                str(len(verses)), str(sum(verse.words for verse in verses)), describeSections(passage)] )
    with open( THIS_FOLDER.joinpath( filename ), 'wt', encoding='utf-8', newline='\n' ) as tsvFile:
        tsvFile.write( '\t'.join( PLAN_COLUMN_HEADERS ) + '\n' )
        for row in rows: tsvFile.write( '\t'.join( row ) + '\n' )
    return rows


def summarise( filename:str, tracks:list[Track] ) -> None:
    """
    Print some statistics about the plan.
    """
    dayWords = [0] * NUM_DAYS
    qualities = Counter()
    for track in tracks:
        for day in range( NUM_DAYS ):
            a, b = track.boundaries[day], track.boundaries[day+1]
            dayWords[day] += sum( item.words for item in track.stream[a:b] )
            if b < len(track.stream): qualities[BREAK_NAMES[track.stream[b].quality]] += 1
    sortedWords = sorted( dayWords )
    print( f"  {filename}: {sum(dayWords):,} words, per day min={sortedWords[0]:,} median={sortedWords[NUM_DAYS//2]:,} max={sortedWords[-1]:,}"
           f"  day breaks: {', '.join(f'{name}={count}' for name,count in qualities.most_common())}" )


def makeTraditionalPlan( explorerFlag:bool ) -> tuple[list[Track],list[str]]:
    """
    Create the tracks for the traditional plan (and check coverage).
    """
    otBooks = [BBB for BBB in OT_BOOKS if BBB not in ('PSA','PRO')]
    ntBooks = list( NT_BOOKS )
    psalmBooks = ['PSA']
    omissions = []
    if explorerFlag:
        otBooks += DC_OT_BOOKS
        ntBooks.insert( ntBooks.index('COL')+1, 'LAO' )
        psalmBooks.append( 'PS2' )
        omissions = loadExplorerDCOmissions()
    trackDefinitions = [('OT',otBooks,DEFAULT_PENALTIES,0.0), ('NT',ntBooks,DEFAULT_PENALTIES,0.0),
                        ('Psalms',psalmBooks,DEFAULT_PENALTIES,PSALMS_MIXING_PENALTY), ('Proverbs',['PRO'],PROVERBS_PENALTIES,0.0)]
    tracks, allRead = [], []
    for trackName, books, penalties, mixingPenalty in trackDefinitions:
        passages = []
        for BBB in books:
            omittedIndices = {n for omission in omissions if omission.BBB==BBB for n in omission.indices()}
            n, numVerses = 0, len( loadBook( BBB ) )
            while n < numVerses: # Make passages from the runs of non-omitted verses
                if n in omittedIndices: n += 1; continue
                start = n
                while n < numVerses and n not in omittedIndices: n += 1
                passages.append( Passage( BBB, start, n ) )
        allRead += passages
        stream = makeStream( passages )
        tracks.append( Track( trackName, stream, partitionStream( stream, NUM_DAYS, penalties, mixingPenalty=mixingPenalty ) ) )
    allBooks = OT_BOOKS + NT_BOOKS + (DC_OT_BOOKS + ['PS2','LAO'] if explorerFlag else [])
    return tracks, checkCoverage( allBooks, allRead, omissions, 'Traditional explorer' if explorerFlag else 'Traditional' )


def makeChronologicalPlan( explorerFlag:bool ) -> tuple[list[Track],list[str]]:
    """
    Create the single track for the chronological plan (and check coverage).
    """
    entries = loadChronologicalOrder( explorerFlag )
    readPassages, droppedPassages, forcedPositions = [], [], set()
    for entry in entries:
        if entry.action == 'read': readPassages += entry.passages
        elif entry.action == 'drop': droppedPassages += entry.passages
        else: forcedPositions.add( sum( p.end-p.start for p in readPassages ) )
    if explorerFlag: droppedPassages += loadExplorerDCOmissions()
    stream = makeStream( readPassages )
    forcedPositions.discard( 0 )
    track = Track( '', stream, partitionStream( stream, NUM_DAYS, DEFAULT_PENALTIES, forcedPositions ) )
    allBooks = OT_BOOKS + NT_BOOKS + (DC_OT_BOOKS + ['PS2','LAO'] if explorerFlag else [])
    return [track], checkCoverage( allBooks, readPassages, droppedPassages, 'Chronological explorer' if explorerFlag else 'Chronological' )


PLANS = [ ('traditionalPlan.tsv', makeTraditionalPlan, False),
          ('chronologicalPlan.tsv', makeChronologicalPlan, False),
          ('traditionalExplorerPlan.tsv', makeTraditionalPlan, True),
          ('chronologicalExplorerPlan.tsv', makeChronologicalPlan, True), ]

def main() -> int:
    allErrors = []
    for filename, makeFunction, explorerFlag in PLANS:
        tracks, errors = makeFunction( explorerFlag )
        if errors:
            allErrors += errors
            for error in errors: print( f"ERROR: {error}", file=sys.stderr )
            print( f"  NOT writing {filename} because of the above error(s)", file=sys.stderr )
            continue
        writePlan( filename, tracks )
        summarise( filename, tracks )
    return 1 if allErrors else 0

if __name__ == '__main__':
    sys.exit( main() )
