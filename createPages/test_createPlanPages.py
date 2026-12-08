#!/usr/bin/env -S uv run
# SPDX-FileCopyrightText: © 2026 Robert Hunt <Freely.Given.org+OBD@gmail.com>
# SPDX-License-Identifier: CC0-1.0
"""Check the reading plan (pln/) pages: plan loading, reading links, and the generated pages.

CHANGELOG:
    2026-12-08 First version.
    2026-12-08 Check the generated pages' classes are all in the stylesheets.
"""
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest import mock

import createPlanPages
from createPlanPages import PLANS, PLANS_FOLDER, NUM_DAYS, parsePlanReference, referenceDisplayText, \
                            loadPlan, readingLinks, makePlanData, makePlanTableHtml, createPlanPages as createThePlanPages
from test_makeTop import get_stub_state
from openbibledata_rust import checkHtmlForMissingStyles


def fakeSectionEntry( n, startC, startV, endC, endV, name ):
    return (n, str(startC), str(startV), str(endC), str(endV), name, 's1', [], [], f'MRK_S{n}.htm')

FAKE_MRK_SECTIONS = [fakeSectionEntry( 0, -1, 0, -1, 9, 'Introduction' ),
                     fakeSectionEntry( 1, 1, 1, 1, 8, 'Yohan the immerser prepares the way' ),
                     fakeSectionEntry( 2, 1, 9, 1, 13, 'Yeshua’s immersion and testing' ),
                     fakeSectionEntry( 3, 1, 14, 1, 20, 'Yeshua calls <span class="x">four</span> fishermen' ),
                     fakeSectionEntry( 4, 1, 21, 1, 28, 'An evil spirit' )]


def fakeContextHref( level, reference, version, state, **kwargs ):
    """
    Like passageContextHref, but only MRK is available.
    """
    BBB, C, V = reference
    if BBB != 'MRK': return None
    return f"{'../'*level}OET/bySec/MRK_S?.htm#C{C}V{V}"


class PlanReferenceTests( unittest.TestCase ):

    def test_parse_references( self ):
        self.assertEqual( parsePlanReference('GEN_1:1-2:3'), ('GEN',1,1,2,3) )
        self.assertEqual( parsePlanReference('PSA_23:1-6'), ('PSA',23,1,23,6) )
        self.assertEqual( parsePlanReference('PRO_3:5'), ('PRO',3,5,3,5) )
        for badReference in ('GEN 1:1', 'GEN_1', 'GEN_2:3-1:1', 'GEN_1:1-'):
            with self.assertRaises( ValueError, msg=badReference ):
                parsePlanReference( badReference )

    def test_display_text( self ):
        self.assertEqual( referenceDisplayText('GEN',1,1,2,3), 'Genesis 1:1–2:3' )
        self.assertEqual( referenceDisplayText('JHN',1,1,1,18), 'Yohan (John) 1:1–18' )
        self.assertEqual( referenceDisplayText('PRO',3,5,3,5), 'Proverbs 3:5' )


class PlanLoadingTests( unittest.TestCase ):

    def test_every_plan_has_every_day( self ):
        for planKey,_pageFilename,tsvFilename,_title,_description in PLANS:
            days = loadPlan( PLANS_FOLDER.joinpath( tsvFilename ) )
            self.assertEqual( len(days), NUM_DAYS, planKey )
            self.assertTrue( all(days), planKey )
            self.assertEqual( [r['reference'] for r in days[0]][:1], ['GEN_1:1-2:25' if planKey=='traditional' else days[0][0]['reference']] )
            if planKey.startswith( 'traditional' ):
                self.assertEqual( {r['track'] for day in days for r in day}, {'OT','NT','Psalms','Proverbs'}, planKey )
            else:
                self.assertEqual( {r['track'] for day in days for r in day}, {''}, planKey )
                self.assertEqual( [r['reference'] for r in days[0]], ['GEN_1:1-2:3','JHN_1:1-18'], planKey )

    def test_bad_plan_file_reports_line( self ):
        with tempfile.TemporaryDirectory() as tempFolder:
            filepath = Path( tempFolder, 'bad.tsv' )
            filepath.write_text( 'Day\tReading\tReference\tVerses\tWords\tSections\n1\tOT\tGEN 1:1\t1\t10\tX\n', encoding='utf-8' )
            with self.assertRaisesRegex( ValueError, r'bad\.tsv line 2' ):
                loadPlan( filepath )


class ReadingLinkTests( unittest.TestCase ):

    def setUp( self ):
        self.state = get_stub_state()
        self.state.sectionsListsForSections = {'OET-RV': {'MRK': FAKE_MRK_SECTIONS}}
        patcher = mock.patch.object( createPlanPages, 'passageContextHref', fakeContextHref )
        patcher.start()
        self.addCleanup( patcher.stop )

    def reading( self, reference, sections=() ):
        BBB, startC, startV, endC, endV = parsePlanReference( reference )
        return {'track':'NT', 'reference':reference, 'BBB':BBB, 'startC':startC, 'startV':startV,
                'endC':endC, 'endV':endV, 'words':100, 'sections':list(sections)}

    def test_sections_in_reading_are_linked( self ):
        startHref, sections = readingLinks( 1, self.reading('MRK_1:9-20'), self.state )
        self.assertEqual( startHref, '../OET/bySec/MRK_S?.htm#C1V9' )
        self.assertEqual( sections, [('Yeshua’s immersion and testing', '../OET/bySec/MRK_S2.htm#Top', False),
                                     ('Yeshua calls four fishermen', '../OET/bySec/MRK_S3.htm#Top', False)] )

    def test_partial_sections( self ):
        _startHref, sections = readingLinks( 1, self.reading('MRK_1:4-10'), self.state )
        self.assertEqual( sections, [('Yohan the immerser prepares the way', '../OET/bySec/MRK_S?.htm#C1V4', True),
                                     ('Yeshua’s immersion and testing', '../OET/bySec/MRK_S2.htm#Top', True)] )

    def test_unbuilt_book_uses_plan_headings( self ):
        startHref, sections = readingLinks( 1, self.reading('GEN_1:1-2:3', ['The six days of creation', 'The garden (part)']), self.state )
        self.assertIsNone( startHref )
        self.assertEqual( sections, [('The six days of creation', None, False), ('The garden', None, True)] )

    def test_table_html( self ):
        days = [[self.reading('MRK_1:9-20')]] + [[self.reading('GEN_1:1-2:3', ['The six days of creation'])]] * (NUM_DAYS-1)
        planData = makePlanData( 1, days, self.state )
        self.assertEqual( planData[0][0][:3], ['NT', 'Markos (Mark) 1:9–20', '../OET/bySec/MRK_S?.htm#C1V9'] )
        tableHtml = makePlanTableHtml( planData )
        self.assertEqual( tableHtml.count('<tr id="D'), NUM_DAYS )
        self.assertIn( '<a href="../OET/bySec/MRK_S3.htm#Top">Yeshua calls four fishermen</a>', tableHtml )
        self.assertIn( '<b>Genesis 1:1–2:3</b>', tableHtml ) # Unlinked
        self.assertNotIn( '<span class="x">', tableHtml )


class CreatePagesTests( unittest.TestCase ):

    def test_create_pages( self ):
        state = get_stub_state()
        state.booksToLoad = {version:['MRK'] for version in state.BibleVersions}
        with tempfile.TemporaryDirectory() as tempFolder, \
             mock.patch.object( createPlanPages, 'passageContextHref', fakeContextHref ):
            folder = Path( tempFolder, 'pln' )
            self.assertTrue( createThePlanPages( 1, folder, state ) )
            expectedFilenames = {'index.htm', 'My.htm', 'readingPlan.js'} \
                        | {pageFilename for _key,pageFilename,*_rest in PLANS} | {f'{planKey}Plan.js' for planKey,*_rest in PLANS}
            self.assertEqual( {path.name for path in folder.iterdir()}, expectedFilenames )

            indexHtml = folder.joinpath( 'index.htm' ).read_text( encoding='utf-8' )
            for _key,pageFilename,*_rest in PLANS:
                self.assertIn( f'href="{pageFilename}"', indexHtml )
            self.assertIn( 'href="My.htm"', indexHtml )

            chronologicalHtml = folder.joinpath( 'Chronological.htm' ).read_text( encoding='utf-8' )
            self.assertEqual( chronologicalHtml.count('<tr id="D'), NUM_DAYS )
            self.assertIn( '../OET/bySec/MRK_', chronologicalHtml ) # Mark is 'built'
            self.assertNotIn( '../OET/bySec/GEN_', chronologicalHtml ) # Genesis isn't

            myHtml = folder.joinpath( 'My.htm' ).read_text( encoding='utf-8' )
            plans = json.loads( re.search( r'data-plans="([^"]+)"', myHtml ).group(1).replace('&quot;','"').replace('&amp;','&') )
            self.assertEqual( list(plans), [planKey for planKey,*_rest in PLANS] )
            for planKey,info in plans.items():
                dataFilename, version = info['src'].split( '?v=' )
                self.assertEqual( len(version), 12 )
                dataJS = folder.joinpath( dataFilename ).read_text( encoding='utf-8' )
                planData = json.loads( dataJS[dataJS.index('] = ')+4:].rstrip().rstrip(';') )
                self.assertEqual( len(planData), NUM_DAYS, planKey )
            self.assertRegex( myHtml, r'<script src="readingPlan\.js\?v=[0-9a-f]{12}"></script>' )

            # Every class used (incl. table/td/ul/label/details ones) must be in the stylesheets
            for pagePath in sorted( folder.glob('*.htm') ):
                with self.subTest( page=pagePath.name ):
                    self.assertEqual( checkHtmlForMissingStyles( pagePath.stem, pagePath.read_text(encoding='utf-8') ), [] )


if __name__ == '__main__':
    unittest.main()
