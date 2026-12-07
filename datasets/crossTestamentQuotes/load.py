#!/usr/bin/env -S uv run
# -\*- coding: utf-8 -\*-
# SPDX-FileCopyrightText: © 2025 Robert Hunt <Freely.Given.org+OBD@gmail.com>
# SPDX-License-Identifier: CC0-1.0
#
# load.py
#
# Module to load cross-testament quotes data file
#
# Copyright (C) 2025 Robert Hunt
# Author: Robert Hunt <Freely.Given.org+OBD@gmail.com>
# This source code is marked with CC0 1.0 Universal. 
#    To view a copy of this license, visit http://creativecommons.org

"""
Module loading Bible cross-testament quotes.

CHANGELOG:
    2025-04-10 ...
"""
from pathlib import Path
from csv import  DictReader
from collections import defaultdict
import logging

# import sys
# sys.path.append( '../../../BibleOrgSys/' )
import BibleOrgSys.BibleOrgSysGlobals as BibleOrgSysGlobals
from BibleOrgSys.BibleOrgSysGlobals import fnPrint, vPrint, dPrint
from BibleOrgSys.Reference.BibleVersificationSystems import BibleVersificationSystem




LAST_MODIFIED_DATE = '2026-10-06' # by RJH
SHORT_PROGRAM_NAME = "LoadCrossTestamentQuotes"
PROGRAM_NAME = "Load cross-Testament quotation references"
PROGRAM_VERSION = '0.11'
PROGRAM_NAME_VERSION = f'{SHORT_PROGRAM_NAME} v{PROGRAM_VERSION}'

DEBUGGING_THIS_MODULE = False


TSV_FILENAME = 'crossTestamentQuotes.tsv'
NUM_EXPECTED_DATA_LINES = 937
EXPECTED_TSV_HEADER = 'NTRef	OTRef	Strength'
NUM_EXPECTED_TABLE_COLUMNS = 3 # NTRef	OTRef	Strength



crossTestamentQuotes_tsv_rows = []
individualQuotingNTRefs, individualQuotedOTRefs = defaultdict( set ), defaultdict( set )
numNTRefVerses = numOTRefVerses = 0
def load() -> bool:
    """
    """
    global crossTestamentQuotes_tsv_rows, individualNTRefs, individualQuotingNTRefs, individualQuotedOTRefs, numNTRefVerses, numOTRefVerses

    # We need to be able to run this function from any folder, so find the path
    thisModulePath = Path(__file__).resolve().parent
    tsvFilepath = thisModulePath.joinpath( TSV_FILENAME )

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"Loading {tsvFilepath}…" )
    with open( tsvFilepath, 'rt', encoding='utf-8') as inputTSVFile:
        initialTSVLines = inputTSVFile.read().rstrip().split( '\n' )
    assert len(initialTSVLines) >= NUM_EXPECTED_DATA_LINES, f"{NUM_EXPECTED_DATA_LINES=:,} {len(initialTSVLines)=:,}"
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  {len(initialTSVLines):,} lines loaded from {TSV_FILENAME}.\n" )

    # Remove any BOM
    if initialTSVLines[0].startswith("\ufeff"):
        if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
            vPrint( 'Normal', DEBUGGING_THIS_MODULE, "  Handling Byte Order Marker (BOM) at start of TSV file…")
        initialTSVLines[0] = initialTSVLines[0][1:]
    assert initialTSVLines[0] == EXPECTED_TSV_HEADER

    # crossTestamentQuotes_tsv_rows = []
    dict_reader = DictReader(initialTSVLines, delimiter='\t' )
    for n, row in enumerate(dict_reader):
        if len(row) != NUM_EXPECTED_TABLE_COLUMNS:
            if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
                vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"Table line {n} has {len(row)} columns instead of {NUM_EXPECTED_TABLE_COLUMNS}!!!")
        crossTestamentQuotes_tsv_rows.append(row)

    bvs = BibleVersificationSystem( 'KJV' )
    for row in crossTestamentQuotes_tsv_rows:
        # print( f"{row=}" )
        assert row['Strength']

        # Handle NT refs
        BBB, CV = row['NTRef'].split( '_' )
        if ',' in CV:
            assert CV.count( ':' ) == 1
            C, Vstr = CV.split( ':' )
            assert C.isdigit()
            for vThing in Vstr.split( ',' ):
                if vThing.isdigit():
                    individualQuotingNTRefs[row['Strength']].add( (BBB, C, V) )
                    numNTRefVerses += 1
                elif '-' in vThing:
                    Vstart, Vend = vThing.split( '-' )
                    for v in range( int(Vstart), int(Vend)+1 ):
                        individualQuotingNTRefs[row['Strength']].add( (BBB, C, str(v)) )
                        numNTRefVerses += 1
                else: assert False, "We want to stop here"
        elif '-' in CV: # hyphen signifies verse range
            C, V = CV.split( ':' )
            Vstart, Vend = V.split( '-' )
            for v in range( int(Vstart), int(Vend)+1 ):
                individualQuotingNTRefs[row['Strength']].add( (BBB, C, str(v)) )
                numNTRefVerses += 1
        else: # assume it's a single verse reference
            C, V = CV.split( ':' )
            assert C.isdigit() and V.isdigit()
            individualQuotingNTRefs[row['Strength']].add( (BBB, C, V) )
            numNTRefVerses += 1

        # Handle OT refs
        BBB, CV = row['OTRef'].replace( '&c', '' ).split( '_' )
        if ';' in CV:
            for CVpart in CV.split( ';' ):
                # print( f"{CVpart=}" )
                if '-' in CVpart:
                    C, V = CVpart.split( ':' )
                    Vstart, Vend = V.split( '-' )
                    for v in range( int(Vstart), int(Vend)+1 ):
                        individualQuotedOTRefs[row['Strength']].add( (BBB, C, str(v)) )
                        numOTRefVerses += 1
                else:
                    assert False, "We want to stop here"
        elif ',' in CV:
            assert CV.count( ':' ) == 1
            C, Vstr = CV.split( ':' )
            assert C.isdigit()
            for vThing in Vstr.split( ',' ):
                if vThing.isdigit():
                    individualQuotedOTRefs[row['Strength']].add( (BBB, C, V) )
                    numOTRefVerses += 1
                elif '-' in vThing:
                    Vstart, Vend = vThing.split( '-' )
                    for v in range( int(Vstart), int(Vend)+1 ):
                        individualQuotedOTRefs[row['Strength']].add( (BBB, C, str(v)) )
                        numOTRefVerses += 1
                else: assert False, "We want to stop here"
        elif '-' in CV: # hyphen signifies verse range
            C, V = CV.split( ':' )
            Vstart, Vend = V.split( '-' )
            for v in range( int(Vstart), int(Vend)+1 ):
                individualQuotedOTRefs[row['Strength']].add( (BBB, C, str(v)) )
                numOTRefVerses += 1
        elif '–' in CV: # en-dash signifies chapter range
            assert CV.count( ':' ) == 2
            CV1, CV2 = CV.split( '–' )
            C1,V1 = CV1.split( ':' )
            C2,V2 = CV2.split( ':' )
            assert int(C2) > int(C1)
            for c in range( int(C1), int(C2)+1 ):
                if c == int(C1):
                    vMax = bvs.getNumVerses( BBB, C1 )
                    for v in range( int(V1), vMax+1 ):
                        individualQuotedOTRefs[row['Strength']].add( (BBB, C1, str(v)) )
                        numOTRefVerses += 1
                elif c < int(C2):
                    vMax = bvs.getNumVerses( BBB, c )
                    for v in range( 1, vMax+1 ):
                        individualQuotedOTRefs[row['Strength']].add( (BBB, C1, str(v)) )
                        numOTRefVerses += 1
                else: # final chapter
                    for v in range( 1, int(V2)+1 ):
                        individualQuotedOTRefs[row['Strength']].add( (BBB, C1, str(v)) )
                        numOTRefVerses += 1
        else: # assume it's a single verse reference
            C, V = CV.split( ':' )
            assert C.isdigit() and V.isdigit()
            individualQuotedOTRefs[row['Strength']].add( (BBB, C, V) )
            numOTRefVerses += 1

    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  Expanded to {numNTRefVerses:,} NT individual verse references.\n" )
    if (DEBUGGING_THIS_MODULE) or BibleOrgSysGlobals.verbosityLevel >= 2:
        vPrint( 'Normal', DEBUGGING_THIS_MODULE, f"  Expanded to {numOTRefVerses:,} OT individual verse references.\n" )

    return True
# end of load.load()


def getIndividualQuotingNTRefs():
    if not individualQuotingNTRefs: load()
    return individualQuotingNTRefs
# end of load.getIndividualQuotingNTRefs()

def getIndividualQuotedOTRefs():
    if not individualQuotedOTRefs: load()
    return individualQuotedOTRefs
# end of load.getIndividualQuotedOTRefs()


def briefDemo() -> None:
    """
    Main program to handle command line parameters and then run what they want.
    """
    BibleOrgSysGlobals.introduceProgram( __name__, PROGRAM_NAME_VERSION, LAST_MODIFIED_DATE )

    load()
# end of load.briefDemo()

def fullDemo() -> None:
    """
    Full demo to check class is working
    """
    BibleOrgSysGlobals.introduceProgram( __name__, PROGRAM_NAME_VERSION, LAST_MODIFIED_DATE )

    load()
# end of load.fullDemo()

if __name__ == '__main__':
    from multiprocessing import freeze_support
    freeze_support() # Multiprocessing support for frozen Windows executables

    # Configure basic Bible Organisational System (BOS) set-up
    parser = BibleOrgSysGlobals.setup( SHORT_PROGRAM_NAME, PROGRAM_VERSION, LAST_MODIFIED_DATE )
    BibleOrgSysGlobals.addStandardOptionsAndProcess( parser )

    fullDemo()

    BibleOrgSysGlobals.closedown( PROGRAM_NAME, PROGRAM_VERSION )
# end of load.py
