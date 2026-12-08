#!/usr/bin/env -S uv run
# -\*- coding: utf-8 -\*-
# SPDX-FileCopyrightText: © 2026 Robert Hunt <Freely.Given.org+OBD@gmail.com>
# SPDX-License-Identifier: CC0-1.0
#
# oetRVSource.py
#
# Lightweight loader of OET-RV ESFM files for building reading plans
#
# Copyright (C) 2026 Robert Hunt
# Author: Robert Hunt <Freely.Given.org+OBD@gmail.com>
# This source code is marked with CC0 1.0 Universal.
#    To view a copy of this license, visit http://creativecommons.org

"""
Lightweight loader of OET-RV ESFM files for building reading plans.

We deliberately don't load the full BibleOrgSys Bible here:
    we only need verses, section/paragraph boundaries, sentence ends and word counts.

Each book is loaded into a list of Verse records (one per \\v marker, so verse ranges like '5-7'
    are one record). Each record notes what sort of break (if any) comes BEFORE that verse.

Run this module directly to list the OET-RV sections of the given book(s), e.g.,
    uv run oetRVSource.py MRK LUK
or to list places where the OET-RV punctuation looks wrong for finding sentence ends, e.g.,
    uv run oetRVSource.py --punctuation GEN EXO

CHANGELOG:
    2026-12-08 First version for the reading plans datasets.
"""
from dataclasses import dataclass, field
from pathlib import Path
import re
import sys


OET_RV_FOLDER = Path(__file__).resolve().parent.joinpath( '../../../OpenEnglishTranslation--OET/translatedTexts/ReadersVersion/' ).resolve()

# Break qualities (what happens BEFORE a verse) -- higher is a better place to stop a day's reading
BREAK_NONE = 0          # Mid-sentence -- never stop here
BREAK_SENTENCE = 1      # The previous verse ended a sentence
BREAK_PARAGRAPH = 2     # Also a new paragraph/stanza (or minor \\s2/\\s3/\\s4 heading)
BREAK_SECTION = 3       # Also a new OET-RV \\s1 (or \\ms1) section
BREAK_BOOK = 4          # Start of a book (or of a separately-listed passage)
BREAK_NAMES = { BREAK_NONE:'none', BREAK_SENTENCE:'sentence', BREAK_PARAGRAPH:'paragraph', BREAK_SECTION:'section', BREAK_BOOK:'book' }

PARAGRAPH_MARKERS = {'p','m','pi1','pi2','mi','b','nb_never','li1','pc','cl'} # \\q1 lines alone don't count (they're just poetry lines)
MINOR_HEADING_MARKERS = {'s2','s3','s4','sr','d','qa','sp','r','mr'}
SECTION_MARKERS = {'s1','ms1'}

WORD_NUMBER_REGEX = re.compile( r'¦\d+(?:\+\d+)*' ) # Also '¦25551+25552' where one word translates several source words
FOOTNOTE_REGEX = re.compile( r'\\f .+?\\f\*' )
XREF_REGEX = re.compile( r'\\x .+?\\x\*' )
ADD_PREFIX_REGEX = re.compile( r'(?<=\\add )[≈*#!?<>^@$%&~=+]+' )
MARKER_REGEX = re.compile( r'\\\+?[a-z0-9]+\*?' )
VERSE_START_REGEX = re.compile( r'\\v (\d+)(?:-(\d+))? ?' )
SENTENCE_END_REGEX = re.compile( r'[.!?…][’”‘“\'")\] ]*$' )
WORD_REGEX = re.compile( r"[A-Za-z0-9À-ɏͰ-Ͽ֐-׿'’-]+" )


@dataclass
class Verse:
    BBB: str
    C: int
    V: int          # First verse number
    lastV: int      # Same as V unless it's a verse range like '5-7'
    text: str = ''  # Cleaned text (no footnotes, cross-references, word numbers or markers)
    words: int = 0
    breakBefore: int = BREAK_NONE
    sectionHeading: str|None = None # Set if a new \\s1 (or \\ms1) section starts with this verse
    parallels: list[str] = field( default_factory=list ) # Any \\r parallel passage references for that section

    def ref( self ) -> str:
        return f"{self.C}:{self.V}" if self.V==self.lastV else f"{self.C}:{self.V}-{self.lastV}"

    def endsSentence( self ) -> bool:
        if not self.text: return True # An empty verse (e.g., missing from the source text) doesn't stop us breaking afterwards
        return bool( SENTENCE_END_REGEX.search( self.text.rstrip() ) )

    def startsLikeContinuation( self ) -> bool:
        """
        Returns True if the verse text starts like the continuation of a sentence,
            e.g., with a lower-case letter or a list number like '₁'.
        """
        text = self.text.lstrip( '“‘"([ ' )
        return bool(text) and (text[0].islower() or text[0] in '₁₂₃₄₅₆₇₈₉')


def cleanText( text:str ) -> str:
    """
    Remove ESFM word numbers, footnotes, cross-references and character markers,
        plus the OET-RV special characters.
    """
    text = WORD_NUMBER_REGEX.sub( '', text )
    text = FOOTNOTE_REGEX.sub( '', text )
    text = XREF_REGEX.sub( '', text )
    text = ADD_PREFIX_REGEX.sub( '', text ) # Drop OET-RV special prefixes inside \\add fields, e.g., '\\add !(Josiah)\\add*'
    text = MARKER_REGEX.sub( '', text )
    for char in '≈→←^': text = text.replace( char, '' )
    return ' '.join( text.split() )


_bookCache:dict[str,list[Verse]] = {}
punctuationQueries:list[str] = [] # Places where the OET-RV punctuation looks wrong (for the editors to check)

def loadBook( BBB:str ) -> list[Verse]:
    """
    Load the given OET-RV book (BOS book code) and return a list of Verse records.

    The first verse of the book is always marked BREAK_BOOK.
    """
    if BBB in _bookCache: return _bookCache[BBB]
    filepath = OET_RV_FOLDER.joinpath( f'OET-RV_{BBB}.ESFM' )
    if not filepath.is_file():
        raise FileNotFoundError( f"Can't find OET-RV source for {BBB}: expected {filepath}" )

    verses:list[Verse] = []
    C = 0
    pendingBreak = BREAK_NONE
    pendingHeading:str|None = None
    pendingParallels:list[str] = []
    currentVerse:Verse|None = None
    textParts:list[str] = []

    def finishVerse() -> None:
        nonlocal currentVerse, textParts
        if currentVerse is not None:
            currentVerse.text = cleanText( ' '.join( textParts ) )
            currentVerse.words = len( WORD_REGEX.findall( currentVerse.text ) )
        currentVerse, textParts = None, []

    def startVerse( V:int, lastV:int ) -> None:
        nonlocal currentVerse, pendingBreak, pendingHeading, pendingParallels
        finishVerse()
        breakBefore = pendingBreak
        if verses and breakBefore < BREAK_SECTION and not verses[-1].endsSentence():
            breakBefore = BREAK_NONE # e.g., a \\q1 or \\p in mid-sentence
        elif verses and breakBefore == BREAK_NONE and verses[-1].endsSentence():
            breakBefore = BREAK_SENTENCE
        elif verses and breakBefore >= BREAK_SECTION and not verses[-1].endsSentence() and not verses[-1].text.endswith(':'):
            print( f"WARNING: OET-RV {BBB} {C}:{V} starts a section but {verses[-1].ref()} doesn't seem to end a sentence: '…{verses[-1].text[-30:]}'", file=sys.stderr )
        if not verses: breakBefore = BREAK_BOOK
        currentVerse = Verse( BBB, C, V, lastV, breakBefore=breakBefore,
                            sectionHeading=pendingHeading if breakBefore>=BREAK_SECTION else None,
                            parallels=pendingParallels if breakBefore>=BREAK_SECTION else [] )
        verses.append( currentVerse )
        pendingBreak, pendingHeading, pendingParallels = BREAK_NONE, None, []

    with open( filepath, 'rt', encoding='utf-8' ) as esfmFile:
        for lineNumber, line in enumerate( esfmFile, start=1 ):
            line = line.rstrip( '\n' )
            if not line.startswith( '\\' ): # Continuation line (shouldn't normally happen)
                if currentVerse is not None: textParts.append( line )
                continue
            marker, _space, rest = line[1:].partition( ' ' )
            if marker == 'c':
                C = int( rest.strip() )
                continue
            if C == 0: continue # Still in the book headers and introduction
            if marker == 'rem' or marker.startswith( 'periph' ): continue
            if marker in SECTION_MARKERS:
                finishVerse()
                pendingBreak = max( pendingBreak, BREAK_SECTION )
                heading = cleanText( rest )
                if marker=='s1' or pendingHeading is None: pendingHeading = heading # \\ms1 is overridden by any following \\s1
                continue
            if marker == 'r':
                finishVerse()
                pendingParallels.append( rest.strip().strip( '()' ) )
                continue
            if marker in MINOR_HEADING_MARKERS:
                finishVerse()
                pendingBreak = max( pendingBreak, BREAK_PARAGRAPH )
                if marker in ('d','qa','sp'): textParts = [] # Not part of the reading text (in our word count)
                continue
            if marker == 'v': rest = f'\\v {rest}' # So we can treat it the same as a verse inside a line
            elif marker in PARAGRAPH_MARKERS:
                pendingBreak = max( pendingBreak, BREAK_PARAGRAPH )
            # Now handle any verses starting in the line
            pos = 0
            for match in VERSE_START_REGEX.finditer( rest ):
                if currentVerse is not None: textParts.append( rest[pos:match.start()] )
                V = int( match.group(1) )
                lastV = int( match.group(2) ) if match.group(2) else V
                startVerse( V, lastV )
                pos = match.end()
            if currentVerse is not None: textParts.append( rest[pos:] )
    finishVerse()
    assert verses, f"No verses found in {filepath}"
    # A previous sentence end followed by (say) a lower-case letter is probably a punctuation problem
    #   in the OET-RV, so we don't treat it as a good place to stop (unless there's a section heading)
    for verse in verses[1:]:
        if BREAK_NONE < verse.breakBefore < BREAK_SECTION and verse.startsLikeContinuation():
            verse.breakBefore = BREAK_NONE
            punctuationQueries.append( f"{BBB} {verse.ref()} starts with '{verse.text[:30]}…' after a sentence end" )
    _bookCache[BBB] = verses
    return verses


def getSections( BBB:str ) -> list[tuple[int,int,str,list[str]]]:
    """
    Return a list of (startIndex, endIndex, heading, parallels) for the book,
        where endIndex is one past the last verse of the section.
    Any verses before the first \\s1 (rare) form an unnamed section.
    """
    verses = loadBook( BBB )
    starts = [n for n,verse in enumerate(verses) if n==0 or verse.breakBefore>=BREAK_SECTION]
    result = []
    for j,start in enumerate( starts ):
        end = starts[j+1] if j+1<len(starts) else len(verses)
        result.append( (start, end, verses[start].sectionHeading or '', verses[start].parallels) )
    return result


def findVerseIndex( BBB:str, C:int, V:int, last:bool=False ) -> int:
    """
    Return the index into the book's verse list of the record containing C:V.
    """
    for n,verse in enumerate( loadBook( BBB ) ):
        if verse.C==C and verse.V<=V<=verse.lastV: return n
    raise ValueError( f"Can't find OET-RV {BBB} {C}:{V}" )


def main( args:list[str] ) -> None:
    if args and args[0] == '--punctuation': # List possible OET-RV punctuation problems in the given books
        for BBB in args[1:]: loadBook( BBB )
        print( '\n'.join( punctuationQueries ) )
        return
    for BBB in args:
        verses = loadBook( BBB )
        print( f"{BBB} ({len(verses)} verse records, {sum(v.words for v in verses):,} words)" )
        for start,end,heading,parallels in getSections( BBB ):
            words = sum( v.words for v in verses[start:end] )
            print( f"  {verses[start].ref()}-{verses[end-1].ref()}\t{end-start}v {words}w\t{heading}{'  ['+'; '.join(parallels)+']' if parallels else ''}" )

if __name__ == '__main__':
    main( sys.argv[1:] )
