#!/usr/bin/env -S uv run
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: CC0-1.0
"""Tests of the MSB/BSB comparison used on parallel and simple verse pages.

CHANGELOG:
    2026-11-30 Check that Greek/Hebrew word links don't cause false MSB highlights
    2026-12-09 Check that a line break isn't highlighted (ROM 9:28 left an unremovable <br> on verse-list pages)
"""
#
# test_msb_bsb_comparison.py
#
# Tests for html.compareMSBWithBSB and html.stripWordLinks.

import unittest

from html import compareMSBWithBSB, stripWordLinks, MSB_DIFFERENCE_HILITE_START, SAME_AS_BSB_HTML


def link( word:str, wordRef:str='MRKc11v8w2', klass:str|None='grkNom' ) -> str:
    classAttribute = f' class="{klass}"' if klass else ''
    return f'<a title="πολλοί (polloi, NMP) from pollos" href="../../ref/GrkWrd/{wordRef}.htm#Top"{classAttribute}>{word}</a>'

def hilite( html:str ) -> str:
    return f'{MSB_DIFFERENCE_HILITE_START}{html}</span>'

FN_CALLER = '<span class="fnCaller">[<a title="Note: CT" href="#fn{v}1">fn</a>]</span>'


class StripWordLinksTests(unittest.TestCase):
    def test_strips_greek_and_hebrew_word_links_only(self):
        html = f'{link("Many")} <a title="x" href="../../ref/HebWrd/GENc1v1w1.htm#Top">in</a> the {FN_CALLER.format(v="MSB")}'
        self.assertEqual(stripWordLinks(html), f'Many in the {FN_CALLER.format(v="MSB")}')


class CompareMSBWithBSBTests(unittest.TestCase):
    def test_mark_11_8_differing_links_dont_highlight_same_word(self):
        # BSB has a word link on "Many [in the crowd]" but MSB doesn't (MT/SR word numbering differs)
        BSBHtml = ('<span class="BSB_verseTextChunk">'
                   f'{link("Many")} [ {link("in")} {link("the")} {link("crowd")} ] spread their cloaks on the road, '
                   'while others [spread] branches they had cut from the fields.</span>')
        MSBHtml = ('<span class="MSB_verseTextChunk">Many [ in the crowd ] spread their cloaks on the road, '
                   f'while others cut branches from the trees and spread [them] on the road.{FN_CALLER.format(v="MSB")}</span>')
        result = compareMSBWithBSB('MRK_11:8', MSBHtml, BSBHtml)
        self.assertEqual(result.count(MSB_DIFFERENCE_HILITE_START), 1)
        self.assertIn(f'while others {hilite("cut")} branches', result)
        self.assertTrue(result.startswith('<span class="MSB_verseTextChunk">Many [ in'))

    def test_same_text_with_different_links_is_same(self):
        BSBHtml = f'<span class="BSB_verseTextChunk">[ All this is ] clear evidence {link("of")} {link("God")}.</span>'
        MSBHtml = f'<span class="MSB_verseTextChunk">[ {link("All")} this is ] {link("clear")} evidence of God.</span>'
        self.assertEqual(compareMSBWithBSB('TH2_1:5', MSBHtml, BSBHtml), SAME_AS_BSB_HTML)

    def test_same_text_with_different_footnote_ids_is_same(self):
        BSBHtml = f'<span class="BSB_verseTextChunk">Some words.{FN_CALLER.format(v="BSB")}</span>'
        MSBHtml = f'<span class="MSB_verseTextChunk">Some words.{FN_CALLER.format(v="MSB")}</span>'
        self.assertEqual(compareMSBWithBSB('test', MSBHtml, BSBHtml), SAME_AS_BSB_HTML)

    def test_highlight_encloses_whole_word_links(self):
        BSBHtml = '<span class="BSB_verseTextChunk">the word of God here.</span>'
        MSBHtml = f'<span class="MSB_verseTextChunk">the word of {link("God", "x1")}{link("’s", "x2")} here.</span>'
        result = compareMSBWithBSB('test', MSBHtml, BSBHtml)
        self.assertIn(f'of {hilite(link("God", "x1") + link("’s", "x2"))} here.', result)

    def test_difference_late_in_word_highlights_whole_word(self):
        BSBHtml = '<span class="BSB_verseTextChunk">their judgment came.</span>'
        MSBHtml = f'<span class="MSB_verseTextChunk">their {link("judgments", klass=None)} came.</span>'
        result = compareMSBWithBSB('test', MSBHtml, BSBHtml)
        self.assertIn(f'their {hilite(link("judgments", klass=None))} came.', result)

    def test_difference_only_after_footnote_caller_is_not_highlighted(self):
        BSBHtml = f'<span class="BSB_verseTextChunk">Some words.{FN_CALLER.format(v="BSB")} More</span>'
        MSBHtml = f'<span class="MSB_verseTextChunk">Some words.{FN_CALLER.format(v="MSB")} Other</span>'
        self.assertEqual(compareMSBWithBSB('test', MSBHtml, BSBHtml), MSBHtml)

    def test_extra_final_word_is_highlighted(self):
        BSBHtml = '<span class="BSB_verseTextChunk">Go now</span>'
        MSBHtml = '<span class="MSB_verseTextChunk">Go now quickly</span>'
        self.assertIn(f'Go now {hilite("quickly")}</span>', compareMSBWithBSB('test', MSBHtml, BSBHtml))

    def test_shorter_word_is_highlighted(self):
        BSBHtml = '<span class="BSB_verseTextChunk">on the roads now</span>'
        MSBHtml = '<span class="MSB_verseTextChunk">on the road now</span>'
        self.assertIn(f'the {hilite("road")} now', compareMSBWithBSB('test', MSBHtml, BSBHtml))

    def test_line_break_difference_isnt_highlighted(self):
        # ROM 9:28: MSB breaks the line where BSB continues, so the first difference is the '\n' before '<br>'
        BSBHtml = '<span class="BSB_verseTextChunk">carry out [His] sentence on the earth thoroughly.</span>'
        MSBHtml = ('<span class="MSB_verseTextChunk">carry out [His] sentence</span>\n<br>\u2003⇔\u202f'
                   '<span class="MSB_verseTextChunk">thoroughly in righteousness.</span>')
        result = compareMSBWithBSB('ROM_9:28', MSBHtml, BSBHtml)
        self.assertEqual(result.count(MSB_DIFFERENCE_HILITE_START), 1)
        self.assertIn('</span>\n<br>\u2003', result) # The line break must stay removable by its callers
        self.assertIn(f'\u2003{hilite("⇔")}\u202f', result)


if __name__ == '__main__':
    unittest.main()
