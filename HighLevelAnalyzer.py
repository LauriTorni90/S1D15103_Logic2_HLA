from saleae.analyzers import HighLevelAnalyzer, AnalyzerFrame, StringSetting, NumberSetting, ChoicesSetting


class Hla(HighLevelAnalyzer):
    result_types = {
        'cmd': {
            'format': 'CMD 0x{{data.value:02X}} {{data.name}}'
        },
        'param': {
            'format': 'PARAM 0x{{data.value:02X}} {{data.info}}'
        },
        'data': {
            'format': 'DATA 0x{{data.value:02X}} {{data.info}}'
        },
        'word': {
            'format': 'A0={{data.a0}} BYTE=0x{{data.value:02X}}'
        },
        'error': {
            'format': 'ERROR {{data.msg}}'
        }
    }

    bit_order = ChoicesSetting(choices=('MSB_FIRST', 'LSB_FIRST'))
    sample_edge = ChoicesSetting(choices=('rising', 'falling'))
    active_cs = ChoicesSetting(choices=('LOW', 'HIGH'))

    def __init__(self):
        self.reset_state()
        self.command_map = {
            0xAF: ('DISON', 0),
            0xAE: ('DISOFF', 0),
            0x66: ('DISSET', 1),
            0x12: ('COMNOR', 0),
            0x16: ('COMRVS', 0),
            0x8A: ('DISSTLIN', 1),
            0xB1: ('PASET', 1),
            0x13: ('CASET', 1),
            0x1D: ('WRRAM', 0),
            0x36: ('DRVSET', 1),
            0x6D: ('DISLINSET', 1),
            0x27: ('PWRCTL', 1),
            0x23: ('BIASSET', 1),
            0x5A: ('SWRST', 1),
            0x00: ('NOP', 0),
            0xE3: ('RDDATASEL', 0),
            0x82: ('RDICREV', 0),
            0xB6: ('RDICLOT', 0),
            0x8D: ('TRDPASET', 0),
            0x93: ('TRDCASET', 0),
            0x96: ('TRDDISSET', 0),
            0x9A: ('TRDDRVSET', 0),
            0x9B: ('TRDPWRCTL', 0),
            0x98: ('TRDDISLINSET', 0),
            0x99: ('TRDFRSEL', 0),
            0x9D: ('TRDCST', 0),
        }

    def reset_state(self):
        self.cs_active = False
        self.current_word_bits = []
        self.word_start = None
        self.last_cmd = None
        self.expected_params = 0
        self.in_wrram = False

    def _is_cs_active(self, value):
        return (value == 0 and self.active_cs == 'LOW') or (value == 1 and self.active_cs == 'HIGH')

    def _bits_to_value(self, bits):
        if self.bit_order == 'MSB_FIRST':
            v = 0
            for b in bits:
                v = (v << 1) | b
            return v
        else:
            v = 0
            for i, b in enumerate(bits):
                v |= (b & 1) << i
            return v

    def _decode_word(self, frame, a0, value):
        if a0 == 0:
            self.in_wrram = False
            name, nparams = self.command_map.get(value, ('UNKNOWN', 0))
            self.last_cmd = value
            self.expected_params = nparams
            if value == 0x1D:
                self.in_wrram = True
            return AnalyzerFrame('cmd', frame.start_time, frame.end_time, {
                'value': value,
                'name': name
            })
        else:
            if self.in_wrram:
                return AnalyzerFrame('data', frame.start_time, frame.end_time, {
                    'value': value,
                    'info': '(WRRAM data)'
                })
            info = '(param)'
            if self.expected_params > 0:
                self.expected_params -= 1
                if self.last_cmd in self.command_map:
                    info = f'for {self.command_map[self.last_cmd][0]}'
            return AnalyzerFrame('param', frame.start_time, frame.end_time, {
                'value': value,
                'info': info
            })

    def decode(self, frame: AnalyzerFrame):
        ftype = frame.type
        data = frame.data

        if ftype == 'digital':
            if 'name' not in data or 'value' not in data:
                return None

            name = data['name']
            value = data['value']

            if name == 'cs':
                new_active = self._is_cs_active(value)
                if self.cs_active and not new_active:
                    self.current_word_bits = []
                    self.word_start = None
                    self.in_wrram = False
                    self.expected_params = 0
                self.cs_active = new_active
                return None

            if not self.cs_active:
                return None

            if name == 'clk':
                want_edge = self.sample_edge
                edge = data.get('edge', '')
                if edge != want_edge:
                    return None

                bit = data.get('mosi')
                if bit is None:
                    return None

                if self.word_start is None:
                    self.word_start = frame.start_time

                self.current_word_bits.append(int(bit))

                if len(self.current_word_bits) == 9:
                    bits = self.current_word_bits[:]
                    self.current_word_bits = []
                    a0 = bits[0]
                    value = self._bits_to_value(bits[1:])
                    out = self._decode_word(frame, a0, value)
                    self.word_start = None
                    return out

        elif ftype == 'spi':
            if 'enable' in data:
                en = data['enable']
                new_active = self._is_cs_active(0 if en else 1)
                if self.cs_active and not new_active:
                    self.current_word_bits = []
                    self.word_start = None
                    self.in_wrram = False
                    self.expected_params = 0
                self.cs_active = new_active
                return None

        return None
