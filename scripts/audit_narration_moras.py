#!/usr/bin/env python3
"""Compare selected Nemo audio-query moras with reviewed Japanese readings."""
from __future__ import annotations

import argparse
import json
import re
from collections.abc import Sequence
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, cast

from jgr.alignment import AlignmentUnit, compose_spoken_text
from jgr.io import load_book, write_stable_json
from jgr.manifest import sha256_file

VOWEL_ROWS = {
    'a': 'アカガサザタダナハバパマヤラワァャ',
    'i': 'イキギシジチヂニヒビピミリヰィ',
    'u': 'ウクグスズツヅヌフブプムユルゥュヴ',
    'e': 'エケゲセゼテデネヘベペメレヱェ',
    'o': 'オコゴソゾトドノホボポモヨロヲォョ',
}
VOWELS = {character: vowel for vowel, characters in VOWEL_ROWS.items() for character in characters}
LONG_VOWELS = dict(zip('aiueo', 'アイウエオ', strict=True))


def read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_bytes())
    if not isinstance(value, dict):
        raise TypeError(f'Expected JSON object: {path}')
    return cast(dict[str, Any], value)


def normalize(text: str) -> str:
    """Normalize equivalent kana and long-vowel spellings for comparison."""
    kana = ''.join(chr(ord(c)+96) if 'ぁ' <= c <= 'ゖ' else c
                   for c in text if 'ぁ' <= c <= 'ゖ' or 'ァ' <= c <= 'ヺ' or c == 'ー')
    output: list[str] = []
    for char in kana:
        prior = VOWELS.get(output[-1]) if output else None
        char = {'ヲ': 'オ', 'ヂ': 'ジ', 'ヅ': 'ズ'}.get(char, char)
        if char == 'ー' and prior:
            char = LONG_VOWELS[prior]
        if char == 'ウ' and prior == 'o':
            char = 'オ'
        if char == 'イ' and prior == 'e':
            char = 'エ'
        output.append(char)
    return ''.join(output)


def expected_reading(spans: Sequence[AlignmentUnit]) -> str:
    output = []
    for span in spans:
        kana = compose_spoken_text([span])
        roman = (span.romaji or '').strip('.,!? ').lower()
        text = span.text.strip('。、？！')
        if text.endswith('は') and roman.endswith('wa'):
            kana = re.sub(r'は(?=[。、？！]?$)', 'わ', kana)
        if text.endswith('へ') and roman.endswith('e'):
            kana = re.sub(r'へ(?=[。、？！]?$)', 'え', kana)
        output.append(kana)
    return ''.join(output)


def audit(repo: Path, inputs: Path, identifiers: Sequence[str]) -> dict[str, Any]:
    differences: list[dict[str, Any]] = []
    sources: dict[str, Any] = {}
    wav_digests: dict[Path, str] = {}
    checked = 0
    for ident in identifiers:
        source, = (repo/'books').glob(f'level-*/batch-*/{ident}-*/book.yaml')
        book = load_book(source)
        narration_path = inputs/ident/'narration.json'
        narration = read_json(narration_path)
        source_sha = sha256_file(source)
        if source_sha != narration['source_sha256']:
            raise ValueError(f'Stale narration: {ident}')
        queries: dict[str, dict[str, str]] = {}
        sources[ident] = {'source_sha256': source_sha,
                          'narration_sha256': sha256_file(narration_path), 'queries': queries}
        expectations = {}
        for scene in book.scenes:
            for line in scene.lines:
                if not line.spans:
                    raise ValueError(f'Missing reviewed reading spans: {ident}/{line.id}')
                for variant in ('guided-story', 'listening-story'):
                    expectations[f'{variant}:{line.id}'] = (
                        expected_reading(line.spans), line.display_text, line.romaji)
        for index, item in enumerate(book.vocabulary, 1):
            for variant in ('prompt', 'reveal'):
                expectations[f'vocabulary:{index:02}:{variant}'] = (
                    item.reading, item.surface, item.romaji)
        expectations['vocabulary:intro'] = ('ことば', 'ことば', 'kotoba')
        for key, (expected, display, romaji) in expectations.items():
            audio = narration['audio'][key]
            path = Path(audio['path'])
            if path not in wav_digests:
                wav_digests[path] = sha256_file(path)
            if wav_digests[path] != audio['sha256']:
                raise ValueError(f'Selected WAV checksum mismatch: {ident}/{key}')
            query_path = path.with_suffix('.query.json')
            record = read_json(query_path)
            if record['normalized_wav_sha256'] != audio['sha256']:
                raise ValueError(f'Query is not bound to selected WAV: {ident}/{key}')
            queries[key] = {'audio_sha256': audio['sha256'], 'query_sha256': sha256_file(query_path)}
            actual = ''.join(m['text'] for phrase in record['query']['accent_phrases'] for m in phrase['moras'])
            checked += 1
            e, a = normalize(expected), normalize(actual)
            if not e:
                raise ValueError(f'No expected pronunciation: {ident}/{key}')
            if e == a:
                continue
            delta = [{'expected': e[i:j], 'actual': a[k:l], 'expected_offset': i, 'actual_offset': k}
                     for tag, i, j, k, l in SequenceMatcher(None, e, a, autojunk=False).get_opcodes()
                     if tag != 'equal']
            differences.append({'id': ident, 'key': key, 'display': display, 'romaji': romaji,
                                'expected': e, 'actual': a, 'delta': delta, 'query_path': str(query_path),
                                'style_id': record['style_id'], 'spoken': record['spoken_text']})
    return {'books': list(identifiers), 'checked': checked, 'sources': sources, 'differences': differences}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--inputs', type=Path, required=True, help='Compilation inputs directory')
    parser.add_argument('--output', type=Path, required=True, help='Write complete query audit JSON')
    parser.add_argument('first', help='First book ID, e.g. 1601 or S0043')
    parser.add_argument('last', help='Last book ID, inclusive')
    args = parser.parse_args()
    first = re.fullmatch(r'(S?)(\d{4})', args.first)
    last = re.fullmatch(r'(S?)(\d{4})', args.last)
    if not first or not last or first[1] != last[1] or int(first[2]) > int(last[2]):
        parser.error('Specify an ascending range with matching book ID prefixes')
    identifiers = [f'{first[1]}{number:04d}' for number in range(int(first[2]), int(last[2])+1)]
    result = audit(args.repo.resolve(), args.inputs.resolve(), identifiers)
    write_stable_json(args.output, result)
    print(f'{result["checked"]} selected queries checked, {len(result["differences"])} differences.')
    for row in result['differences']:
        print(row['id'], row['key'], row['expected'], '->', row['actual'], row['delta'])
    if result['differences']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
