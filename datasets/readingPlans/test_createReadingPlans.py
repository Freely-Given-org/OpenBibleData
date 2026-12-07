#!/usr/bin/env -S uv run
# -\*- coding: utf-8 -\*-
# SPDX-FileCopyrightText: © 2026 Robert Hunt <Freely.Given.org+OBD@gmail.com>
# SPDX-License-Identifier: CC0-1.0
#
# test_createReadingPlans.py
#
# Tests for the reading plan datasets (and the code that creates them)
#
# Copyright (C) 2026 Robert Hunt
# Author: Robert Hunt <Freely.Given.org+OBD@gmail.com>
# This source code is marked with CC0 1.0 Universal.
#    To view a copy of this license, visit http://creativecommons.org

"""
Tests for the reading plan datasets (and the code that creates them).

Checks the generated .tsv files as they are on disk, so run createReadingPlans.py first:
    uv run test_createReadingPlans.py -v

CHANGELOG:
    2026-12-08 First version.
"""
from collections import Counter, defaultdict
from csv import reader as csvReader
import unittest

import createReadingPlans as crp
from createReadingPlans import Passage, StreamItem, parseReference, formatPassage, partitionStream, checkCoverage, NUM_DAYS
from oetRVSource import loadBook, BREAK_NONE, BREAK_SENTENCE, BREAK_PARAGRAPH, BREAK_SECTION, BREAK_BOOK


def readPlan( filename:str ) -> list[list[str]]:
    with open( crp.THIS_FOLDER.joinpath( filename ), 'rt', encoding='utf-8', newline='' ) as planFile:
        rows = list( csvReader( planFile, delimiter='\t', quoting=3 ) )
    assert rows[0] == crp.PLAN_COLUMN_HEADERS, f"{filename} has unexpected header {rows[0]}"
    return rows[1:]


def readingsByDay( rows:list[list[str]] ) -> dict[int,list[tuple[str,Passage]]]:
    result = defaultdict( list )
    for row in rows: result[int(row[0])].append( (row[1], parseReference(row[2])) )
    return result


class TestReferences( unittest.TestCase ):
    def test_round_trips( self ):
        for referenceString in ('GEN_1:1-2:3', 'PSA_23:1-6', 'JHN_1:1-18', 'PRO_1:1', 'JN2_1:1-13'):
            self.assertEqual( formatPassage( parseReference( referenceString ) ), referenceString )

    def test_short_forms( self ):
        self.assertEqual( formatPassage( parseReference( 'RUT' ) ), 'RUT_1:1-4:22' )
        self.assertEqual( formatPassage( parseReference( 'PSA_117' ) ), 'PSA_117:1-2' )
        self.assertEqual( formatPassage( parseReference( 'MRK_2:23-3:6' ) ), 'MRK_2:23-3:6' )
        self.assertEqual( formatPassage( parseReference( 'NUM_1-14' ) ), 'NUM_1:1-14:45' )

    def test_bad_references( self ):
        for referenceString in ('XYZ_1:1', 'GEN_51', 'GEN_2:3-1:1', 'Gen 1:1'):
            with self.assertRaises( (ValueError, FileNotFoundError), msg=referenceString ):
                parseReference( referenceString )


class TestOETRVSource( unittest.TestCase ):
    def test_first_sections( self ):
        genesis = loadBook( 'GEN' )
        self.assertEqual( genesis[0].breakBefore, BREAK_BOOK )
        self.assertEqual( genesis[0].sectionHeading, 'The six days of creation' )
        index = parseReference( 'GEN_2:4' ).start
        self.assertEqual( genesis[index].breakBefore, BREAK_SECTION )

    def test_text_is_cleaned( self ):
        for verse in loadBook( 'GES' )[:5] + loadBook( 'GEN' )[:5]:
            for unwanted in ('\\', '¦', '≈', '→'):
                self.assertNotIn( unwanted, verse.text, verse.ref() )

    def test_continuations_are_not_breaks( self ):
        proverbs = loadBook( 'PRO' )
        index = parseReference( 'PRO_6:17' ).start # Starts '₁ arrogant eyes' after 6:16 lists 'six things…'
        self.assertEqual( proverbs[index].breakBefore, BREAK_NONE )


class TestPartitioning( unittest.TestCase ):
    def makeStream( self, qualities:list[int] ) -> list[StreamItem]:
        return [StreamItem( 'GEN', n, 10, quality ) for n,quality in enumerate(qualities)]

    def test_never_breaks_mid_sentence( self ):
        qualities = [BREAK_BOOK] + [BREAK_NONE,BREAK_NONE,BREAK_SENTENCE,BREAK_NONE,BREAK_PARAGRAPH,BREAK_NONE,BREAK_NONE,BREAK_SECTION] * 20
        stream = self.makeStream( qualities )
        boundaries = partitionStream( stream, 10, crp.DEFAULT_PENALTIES )
        self.assertEqual( len(boundaries), 11 )
        for boundary in boundaries[1:-1]:
            self.assertGreaterEqual( stream[boundary].quality, BREAK_SENTENCE )

    def test_prefers_sections( self ):
        qualities = [BREAK_BOOK] + ([BREAK_PARAGRAPH]*4 + [BREAK_SECTION]) * 20
        stream = self.makeStream( qualities )
        boundaries = partitionStream( stream, 20, crp.DEFAULT_PENALTIES )
        for boundary in boundaries[1:-1]:
            self.assertEqual( stream[boundary].quality, BREAK_SECTION )

    def test_forced_breaks( self ):
        stream = self.makeStream( [BREAK_BOOK] + [BREAK_SECTION]*99 )
        boundaries = partitionStream( stream, 10, crp.DEFAULT_PENALTIES, {3} )
        self.assertEqual( boundaries[1], 3 )


class TestCoverageChecking( unittest.TestCase ):
    def test_detects_problems( self ):
        ruth = parseReference( 'RUT' )
        self.assertEqual( checkCoverage( ['RUT'], [ruth], [], 'Test' ), [] )
        self.assertEqual( len( checkCoverage( ['RUT'], [Passage('RUT',0,10)], [], 'Test' ) ), 1 ) # Not all read
        self.assertEqual( len( checkCoverage( ['RUT'], [ruth], [Passage('RUT',0,1)], 'Test' ) ), 1 ) # Read and dropped
        self.assertEqual( len( checkCoverage( ['RUT'], [ruth, Passage('RUT',0,1)], [], 'Test' ) ), 1 ) # Read twice
        self.assertEqual( len( checkCoverage( ['RUT'], [ruth, parseReference('JNA')], [], 'Test' ) ), 1 ) # Unexpected book


class TestPlanFiles( unittest.TestCase ):
    def checkCommon( self, filename:str ) -> dict[int,list[tuple[str,Passage]]]:
        rows = readPlan( filename )
        days = readingsByDay( rows )
        self.assertEqual( sorted(days), list(range(1,NUM_DAYS+1)), f"{filename} should have days 1..{NUM_DAYS}" )
        for row in rows:
            passage = parseReference( row[2] )
            verses = loadBook( passage.BBB )[passage.start:passage.end]
            self.assertEqual( int(row[3]), len(verses), row )
            self.assertEqual( int(row[4]), sum(verse.words for verse in verses), row )
        return days

    def checkEndsOfDays( self, filename:str, days, trackName:str|None=None ) -> None:
        """
        Check that each day (in the given track) finishes at a sentence end,
            and that the next day starts at a sensible place.
        """
        for day, readings in days.items():
            passages = [passage for name,passage in readings if trackName is None or name==trackName]
            last = passages[-1]
            lastVerse = loadBook( last.BBB )[last.end-1]
            self.assertTrue( lastVerse.endsSentence(), f"{filename} day {day} ends mid-sentence at {last.BBB} {lastVerse.ref()}: '…{lastVerse.text[-40:]}'" )
            first = passages[0]
            firstVerse = loadBook( first.BBB )[first.start]
            self.assertGreaterEqual( firstVerse.breakBefore, BREAK_SENTENCE, f"{filename} day {day} starts badly at {first.BBB} {firstVerse.ref()}" )

    def checkCoverageOfFile( self, filename:str, days, books:list[str], dropped:list[Passage] ) -> None:
        readPassages = [passage for readings in days.values() for _name,passage in readings]
        self.assertEqual( checkCoverage( books, readPassages, dropped, filename ), [] )

    def sectionBreakFraction( self, days, trackName:str|None=None ) -> float:
        counts = Counter()
        for day in range( 2, NUM_DAYS+1 ):
            first = [passage for name,passage in days[day] if trackName is None or name==trackName][0]
            counts[loadBook( first.BBB )[first.start].breakBefore >= BREAK_SECTION] += 1
        return counts[True] / (NUM_DAYS-1)

    def test_traditional_plans( self ):
        for filename, explorerFlag in (('traditionalPlan.tsv',False), ('traditionalExplorerPlan.tsv',True)):
            with self.subTest( filename=filename ):
                days = self.checkCommon( filename )
                for day, readings in days.items():
                    self.assertEqual( {name for name,_passage in readings}, {'OT','NT','Psalms','Proverbs'}, f"{filename} day {day}" )
                for trackName in ('OT','NT','Psalms','Proverbs'):
                    self.checkEndsOfDays( filename, days, trackName )
                for trackName in ('OT','NT'):
                    self.assertGreater( self.sectionBreakFraction( days, trackName ), 0.8, f"{filename} {trackName}" )
                books = crp.OT_BOOKS + crp.NT_BOOKS + (crp.DC_OT_BOOKS + ['PS2','LAO'] if explorerFlag else [])
                self.checkCoverageOfFile( filename, days, books, crp.loadExplorerDCOmissions() if explorerFlag else [] )
                # Check the books are in the expected tracks
                for readings in days.values():
                    for name, passage in readings:
                        if name == 'Psalms' and passage.BBB == 'PSA': # Two psalms in a day are only read whole
                            verses = loadBook( 'PSA' )
                            if verses[passage.start].C != verses[passage.end-1].C:
                                self.assertEqual( verses[passage.start].V, 1, formatPassage(passage) )
                                self.assertTrue( passage.end==len(verses) or verses[passage.end].V==1, formatPassage(passage) )
                        if name == 'Proverbs': self.assertEqual( passage.BBB, 'PRO' )
                        elif name == 'Psalms': self.assertIn( passage.BBB, ('PSA','PS2') )
                        elif name == 'NT': self.assertIn( passage.BBB, crp.NT_BOOKS + ['LAO'] )
                        else: self.assertIn( passage.BBB, crp.OT_BOOKS + crp.DC_OT_BOOKS )

    def test_chronological_plans( self ):
        for filename, explorerFlag in (('chronologicalPlan.tsv',False), ('chronologicalExplorerPlan.tsv',True)):
            with self.subTest( filename=filename ):
                days = self.checkCommon( filename )
                self.assertEqual( [formatPassage(passage) for _name,passage in days[1]], ['GEN_1:1-2:3','JHN_1:1-18'] )
                self.checkEndsOfDays( filename, days )
                self.assertGreater( self.sectionBreakFraction( days ), 0.9 )
                entries = crp.loadChronologicalOrder( explorerFlag )
                dropped = [passage for entry in entries if entry.action=='drop' for passage in entry.passages]
                if explorerFlag: dropped += crp.loadExplorerDCOmissions()
                books = crp.OT_BOOKS + crp.NT_BOOKS + (crp.DC_OT_BOOKS + ['PS2','LAO'] if explorerFlag else [])
                self.checkCoverageOfFile( filename, days, books, dropped )
                # The plan follows the order file
                expected = [passage for entry in entries if entry.action=='read' for passage in entry.passages]
                actualVerses = [(passage.BBB,n) for day in range(1,NUM_DAYS+1) for _name,passage in days[day] for n in passage.indices()]
                expectedVerses = [(passage.BBB,n) for passage in expected for n in passage.indices()]
                self.assertEqual( actualVerses, expectedVerses )

    def test_drops_have_reasons( self ):
        for entry in crp.loadChronologicalOrder( True ) + crp.loadChronologicalOrder( False ):
            if entry.action == 'drop':
                self.assertTrue( entry.comment, f"{crp.CHRONOLOGICAL_ORDER_FILENAME} line {entry.lineNumber} drop needs a reason" )

    def test_explorer_plans_are_longer( self ):
        for standard, explorer in (('traditionalPlan.tsv','traditionalExplorerPlan.tsv'), ('chronologicalPlan.tsv','chronologicalExplorerPlan.tsv')):
            standardWords = sum( int(row[4]) for row in readPlan( standard ) )
            explorerWords = sum( int(row[4]) for row in readPlan( explorer ) )
            self.assertGreater( explorerWords, standardWords * 1.1 )


if __name__ == '__main__':
    unittest.main()
