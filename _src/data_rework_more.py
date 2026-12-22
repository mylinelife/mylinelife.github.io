"""Реворк партий 3-8 и младших арканов (22.12.2026): каждая партия в своём файле data_rw_*.py, формат как в data_rework.REWORK."""
from data_rw_runes_a import REWORK as _runes_a
from data_rw_runes_b import REWORK as _runes_b
from data_rw_runes_c import REWORK as _runes_c
from data_rw_majors import REWORK as _majors
from data_rw_wands import REWORK as _wands
from data_rw_cups import REWORK as _cups
from data_rw_swords import REWORK as _swords
from data_rw_pentacles import REWORK as _pentacles

REWORK_MORE = {**_runes_a, **_runes_b, **_runes_c, **_majors, **_wands, **_cups, **_swords, **_pentacles}
