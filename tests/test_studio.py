from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

import cv2
import numpy as np
from controller import Controller, State, load


def hand(pose, x=100, pinch=False):
    p = np.zeros((21, 3))
    p[0] = x, 160, 0
    for bit, j in zip(pose, [5,9,13,17]):
        p[j] = x, 120, 0
        p[j+1] = x, 90, 0
        p[j+3] = x, 50 if bit=='1' else 110, 0
    p[4] = p[8] + (0 if pinch else 40,0,0)
    return p


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.mac = Mock()
        self.ctrl = Controller(load(), self.mac)
        self.image = np.zeros((200, 250, 3), np.uint8)

    def step(self, t, pose, pinch=False, x=100):
        hands = [] if not pose else [hand(pose, x, pinch)]
        return self.ctrl.step(hands,self.image.shape,t)

    def test_menu_and_arm(self):
        for t in (0,.7):
            self.step(t,'1110')
        self.assertEqual(self.ctrl.state,State.MENU)
        for t in (.8,1.5,1.9):
            self.step(t,'1100')
        self.assertEqual(self.ctrl.mode,'2')
        self.assertFalse(self.ctrl.armed)
        self.step(2.3,None)
        for t in (2.4,3.4,4.5):
            self.step(t,'0111',True)
        self.assertTrue(self.ctrl.armed)
        self.mac.click.assert_not_called()
        self.step(5,None)
        self.step(5.1,'1110')
        self.step(5.9,'1110')
        self.assertFalse(self.ctrl.armed)
        self.step(15,None)
        self.assertEqual(self.ctrl.state,State.ACTIVE)

    def test_drawing(self):
        d = self.ctrl.intent
        self.step(0,'1000',True)
        self.assertTrue(d.render(self.image).any())
        self.step(.1,'1000',True,140)
        self.step(.2,'1100')
        self.assertEqual(len(d.strokes),1)
        self.step(.5,'1100')
        self.assertFalse(d.render(self.image)[50,100].any())
        d.key('u',False,None,None)
        self.assertTrue(d.render(self.image)[50,100].any())
        for t in (.6,1.2,2):
            self.step(t,'1001')
        self.assertEqual(d.color,1)
        d.key('+',False,None,None)
        self.assertEqual(d.settings['width'],7)
        with TemporaryDirectory() as folder:
            name = d.key('s',False,Path(folder),self.image.shape)
            png = cv2.imread(str(Path(folder)/'drawings'/name))
            self.assertTrue((png[0,0]==255).all())
            self.assertFalse((png[50,100]==255).all())

    def test_mouse(self):
        self.ctrl.select('2')
        self.mac.ready.return_value.size.return_value = (1000,500)
        self.ctrl.toggle()
        self.step(0,'1000')
        self.step(.02,'1000',False,200)
        self.assertEqual(self.mac.move.call_count,2)
        for t in (.1,.2):
            self.step(t,'0000',True)
        self.mac.click.assert_called_once()
        self.step(.3,'1111')
        self.step(.5,'1111',False,190)
        self.mac.tabs.assert_called_once()
        self.step(3,None)
        self.assertFalse(self.ctrl.armed)

    def test_volume(self):
        self.ctrl.select('1')
        self.step(0,'1000')
        self.mac.volume.assert_not_called()
        self.ctrl.toggle()
        self.mac.volume.return_value = 76
        self.step(.1,'1000')
        self.assertEqual(self.ctrl.intent.actual,76)
        self.ctrl.select('3')
        self.assertFalse(self.ctrl.armed)

    def test_cube(self):
        self.ctrl.select('4')
        self.ctrl.step([hand('1110'),hand('1110',180)], self.image.shape, 0)
        self.assertTrue(self.ctrl.intent.render(self.image).any())
        self.assertIsNone(self.ctrl.candidate)
