#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
#     ||          ____  _ __
#  +------+      / __ )(_) /_______________ _____  ___
#  | 0xBC |     / __  / / __/ ___/ ___/ __ `/_  / / _ \
#  +------+    / /_/ / / /_/ /__/ /  / /_/ / / /_/  __/
#   ||  ||    /_____/_/\__/\___/_/   \__,_/ /___/\___/
#
#  Copyright (C) 2011-2023 Bitcraze AB
#
#  Crazyflie Nano Quadcopter Client
#
#  This program is free software; you can redistribute it and/or
#  modify it under the terms of the GNU General Public License
#  as published by the Free Software Foundation; either version 2
#  of the License, or (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.

#  You should have received a copy of the GNU General Public License along with
#  this program; if not, write to the Free Software Foundation, Inc.,
#  51 Franklin Street, Fifth Floor, Boston, MA  02110-1301, USA.

"""
This class provides a spin box with hexadecimal numbers and arbitrarily length
(i.e. not limited by 32 bit).
"""

from PyQt6.QtGui import QRegularExpressionValidator
from PyQt6.QtCore import QRegularExpression
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QAbstractSpinBox

__author__ = 'Bitcraze AB'
__all__ = ['HexSpinBox']


class HexSpinBox(QAbstractSpinBox):
    valueChanged = pyqtSignal(object)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Accept either decimal numbers or 0x-prefixed hexadecimal values.
        # Decimal form may be longer than 10 digits for large radio addresses.
        regexp = QRegularExpression('^(?:0[xX][0-9A-Fa-f]{1,16}|[0-9]{1,20})$')
        self.validator = QRegularExpressionValidator(regexp)
        self.setValue(0)

    def validate(self, text, pos):
        from PyQt6.QtGui import QValidator

        if text is None or text == "":
            return QValidator.State.Intermediate

        validator_state, _, _ = self.validator.validate(text, pos)
        if validator_state != QValidator.State.Invalid:
            return validator_state, text, pos

        lower_text = text.lower()
        if lower_text == '0x' or lower_text == '0':
            return QValidator.State.Intermediate, text, pos
        if lower_text.startswith('0x') and len(lower_text) <= 18:
            # Allow deleting back to the prefix while editing.
            for ch in lower_text[2:]:
                if ch not in '0123456789abcdef':
                    return QValidator.State.Invalid, text, pos
            return QValidator.State.Intermediate, text, pos

        return QValidator.State.Invalid, text, pos

    def textFromValue(self, value):
        # Display values in canonical hex form so backend URIs use hex addresses
        return "0x%X" % value

    def valueFromText(self, text):
        text = str(text).strip()
        if text == "":
            return 0
        # Allow incomplete '0x' to be treated as 0
        if text.lower().startswith('0x') and len(text) <= 2:
            return 0
        # If user enters a short decimal (like '1'..'255'), interpret it as
        # the least-significant byte appended to the default radio address
        # (0xE7E7E7E7E7). This helps entering short UWB IDs.
        if text.isdigit():
            try:
                dec = int(text, 10)
            except Exception:
                dec = None
            if dec is not None and 0 <= dec <= 0xFF and len(text) <= 3:
                default_addr = 0xE7E7E7E7E7
                return (default_addr & ~0xFF) | dec
        try:
            return int(text, 0)
        except ValueError:
            # As a last resort try to parse any trailing digits (decimal)
            s = ''.join(ch for ch in text if ch.isdigit())
            if s:
                return int(s, 10)
            raise

    def setValue(self, value):
        self._value = value
        self.lineEdit().setText(self.textFromValue(value))
        self.valueChanged.emit(self._value)

    def placeholderText(self):
        return self.lineEdit().placeholderText()

    def setPlaceholderText(self, text):
        self.lineEdit().setPlaceholderText(text)

    def value(self):
        try:
            self._value = self.valueFromText(self.lineEdit().text())
        except Exception:
            # Keep previous value on parse errors
            pass
        return self._value

    def stepBy(self, steps):
        self.setValue(self._value + steps)

    def stepEnabled(self):
        return (QAbstractSpinBox.StepEnabledFlag.StepUpEnabled | QAbstractSpinBox.StepEnabledFlag.StepDownEnabled)

    def is_text_different_from_value(self):
        try:
            return self._value != self.valueFromText(self.lineEdit().text())
        except ValueError:
            return True
