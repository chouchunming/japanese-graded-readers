from __future__ import annotations

import re
from collections import Counter
from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, ConfigDict
from sudachipy import dictionary, tokenizer  # type: ignore[import-untyped]

from jgr.alignment import (
    AlignmentUnit,
    compose_display_text,
    compose_reading,
    compose_romaji,
    compose_spoken_text,
)
from jgr.levels import LevelProfile
from jgr.models import BookSpec, LineSpec

IssueSeverity = Literal["error", "warning"]
TokenCategory = Literal["core", "functional_exempt", "proper_name", "onomatopoeia", "exception"]
KNOWN_CHARACTER_NAMES = {"ミナ", "ケン", "ユキ", "ムギ"}
LEMMA_ALIASES = {
    "いい": "良い",
    "あたたかい": "暖かい",
    "おいしい": "美味しい",
}
ROMAJI_PATTERN = re.compile(r"[A-Za-zĀĪŪĒŌāīūēō'.,!? -]+")
BEGINNER_ROMAJI_LEVEL_PATTERN = re.compile(r"Start|[01][A-D]", re.IGNORECASE)


def beginner_level_requires_romaji(level: str) -> bool:
    return BEGINNER_ROMAJI_LEVEL_PATTERN.fullmatch(level) is not None


class ValidationIssue(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    path: str
    code: str
    message: str
    severity: IssueSeverity


class TokenClassification(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    path: str
    surface: str
    lemma: str
    category: TokenCategory


class ValidationReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    errors: tuple[ValidationIssue, ...]
    warnings: tuple[ValidationIssue, ...]
    tokens: tuple[TokenClassification, ...]
    human_review_required: bool = True
    review_notes: tuple[str, ...] = ("naturalness", "image_semantics")

    @property
    def valid(self) -> bool:
        return not self.errors


@lru_cache(maxsize=1)
def _tokenizer() -> tokenizer.Tokenizer:
    return dictionary.Dictionary().tokenizer()


def _is_japanese_character(character: str) -> bool:
    codepoint = ord(character)
    return (
        0x3040 <= codepoint <= 0x30FF
        or 0x3400 <= codepoint <= 0x4DBF
        or 0x4E00 <= codepoint <= 0x9FFF
        or 0xF900 <= codepoint <= 0xFAFF
        or character in {"々", "〆", "ヶ", "ー"}
    )


def _contains_kanji(value: str) -> bool:
    return any(0x3400 <= ord(character) <= 0x9FFF for character in value)


def count_japanese_characters(book: BookSpec) -> int:
    return sum(
        1
        for scene in book.scenes
        for line in scene.lines
        for character in line.display_text
        if _is_japanese_character(character)
    )


def _issue(path: str, code: str, message: str, severity: IssueSeverity) -> ValidationIssue:
    return ValidationIssue(path=path, code=code, message=message, severity=severity)


def _first_sentence(line: LineSpec) -> str:
    return re.split(r"[。！？!?]", line.display_text, maxsplit=1)[0].strip()


def _validate_alignment_units(
    units: tuple[AlignmentUnit, ...],
    path: str,
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for unit_index, unit in enumerate(units):
        unit_path = f"{path}[{unit_index}]"
        if _contains_kanji(unit.text) and (
            unit.reading is None or not unit.reading.strip()
        ):
            issues.append(
                _issue(
                    f"{unit_path}.reading",
                    "alignment_unit_reading_required",
                    "Schema 3 kanji alignment units require a reading",
                    "error",
                )
            )
        if unit.romaji is None or not unit.romaji.strip():
            issues.append(
                _issue(
                    f"{unit_path}.romaji",
                    "alignment_unit_romaji_required",
                    "Schema 3 alignment units require reviewed romaji",
                    "error",
                )
            )
        elif (
            any(character.isspace() for character in unit.romaji)
            or ROMAJI_PATTERN.fullmatch(unit.romaji) is None
        ):
            issues.append(
                _issue(
                    f"{unit_path}.romaji",
                    "alignment_unit_romaji_format_invalid",
                    "Alignment unit romaji must be canonical and whitespace-free",
                    "error",
                )
            )
    if units and units[-1].space_after:
        issues.append(
            _issue(
                f"{path}[{len(units) - 1}].space_after",
                "alignment_final_boundary_invalid",
                "The final alignment unit cannot end with a word boundary",
                "error",
            )
        )
    return issues


def _katakana_to_hiragana(value: str) -> str:
    return "".join(
        chr(ord(character) - 0x60) if "ァ" <= character <= "ヶ" else character
        for character in value
    )


def _classify_line(
    *,
    line: LineSpec,
    path: str,
    scene_id: str,
    book: BookSpec,
    profile: LevelProfile,
) -> tuple[list[TokenClassification], list[ValidationIssue]]:
    lexicon = {entry.lemma: entry for entry in profile.lexicon}
    lexicon_by_reading = {
        entry.reading: entry for entry in profile.lexicon if entry.reading not in {"きる"}
    }
    exception_lemmas = {
        exception.lemma
        for exception in book.lexical_exceptions
        if scene_id in exception.supporting_scene_ids
    }
    exception_phrases = {
        lemma for lemma in exception_lemmas if len(lemma) > 1 and lemma in line.display_text
    }
    text = line.display_text
    classifications = [
        TokenClassification(
            path=path,
            surface=phrase,
            lemma=phrase,
            category="exception",
        )
        for phrase in sorted(exception_phrases)
    ]
    for phrase in exception_phrases:
        text = text.replace(phrase, " ")

    issues: list[ValidationIssue] = []
    for token_value in _tokenizer().tokenize(text, tokenizer.Tokenizer.SplitMode.C):
        surface = token_value.surface()
        if not any(_is_japanese_character(character) for character in surface):
            continue
        lemma = token_value.dictionary_form()
        normalized_lemma = LEMMA_ALIASES.get(lemma, lemma)
        reading = _katakana_to_hiragana(token_value.reading_form())
        entry = (
            lexicon.get(normalized_lemma)
            or lexicon.get(surface)
            or lexicon_by_reading.get(reading)
        )
        if entry is not None:
            category: TokenCategory = entry.category
        elif lemma in exception_lemmas or surface in exception_lemmas:
            category = "exception"
        elif surface in KNOWN_CHARACTER_NAMES:
            category = "proper_name"
        elif any(part in {"助詞", "助動詞", "接続詞"} for part in token_value.part_of_speech()):
            category = "functional_exempt"
        elif lemma.endswith("い") and lemma[:-1] in lexicon:
            category = "core"
        elif "固有名詞" in token_value.part_of_speech():
            category = "proper_name"
        else:
            issues.append(
                _issue(
                    path,
                    "out_of_lexicon",
                    f"Content lemma is outside Level {profile.id}: {lemma}",
                    "error",
                )
            )
            continue
        classifications.append(
            TokenClassification(path=path, surface=surface, lemma=lemma, category=category)
        )
    return classifications, issues


def validate_book(book: BookSpec, profile: LevelProfile) -> ValidationReport:
    errors: list[ValidationIssue] = []
    warnings: list[ValidationIssue] = []
    classifications: list[TokenClassification] = []

    if book.schema_version not in {2, 3}:
        errors.append(
            _issue(
                "schema_version",
                "book_schema_version_required",
                f"Level {profile.id} requires book schema version 2 or 3",
                "error",
            )
        )

    vocabulary_count = len(book.vocabulary)
    if not profile.vocabulary_count.min <= vocabulary_count <= profile.vocabulary_count.max:
        errors.append(
            _issue(
                "vocabulary",
                "vocabulary_count_invalid",
                (
                    f"Vocabulary count {vocabulary_count} is outside "
                    f"{profile.vocabulary_count.min}-{profile.vocabulary_count.max}"
                ),
                "error",
            )
        )

    for vocabulary_index, vocabulary in enumerate(book.vocabulary):
        if re.fullmatch(r"s[0-9]+", vocabulary.translation_zh_tw.strip(), re.IGNORECASE):
            errors.append(
                _issue(
                    f"vocabulary[{vocabulary_index}].translation_zh_tw",
                    "vocabulary_translation_is_scene_id",
                    "Vocabulary translation contains a scene identifier instead of a translation",
                    "error",
                )
            )

    if profile.require_romaji:
        for vocabulary_index, vocabulary in enumerate(book.vocabulary):
            vocabulary_path = f"vocabulary[{vocabulary_index}].romaji"
            if vocabulary.romaji is None or not vocabulary.romaji.strip():
                errors.append(
                    _issue(
                        vocabulary_path,
                        "vocabulary_romaji_required",
                        "Canonical vocabulary romaji is required",
                        "error",
                    )
                )
            elif ROMAJI_PATTERN.fullmatch(vocabulary.romaji) is None:
                errors.append(
                    _issue(
                        vocabulary_path,
                        "vocabulary_romaji_format_invalid",
                        (
                            "Vocabulary romaji contains characters outside the "
                            f"{profile.romanization_system} contract"
                        ),
                        "error",
                    )
                )

    if book.schema_version == 3:
        for vocabulary_index, vocabulary in enumerate(book.vocabulary):
            vocabulary_path = f"vocabulary[{vocabulary_index}]"
            errors.extend(
                _validate_alignment_units(vocabulary.spans, f"{vocabulary_path}.spans")
            )
            if vocabulary.surface != compose_display_text(vocabulary.spans):
                errors.append(
                    _issue(
                        f"{vocabulary_path}.surface",
                        "vocabulary_surface_alignment_mismatch",
                        "Vocabulary surface does not match its alignment units",
                        "error",
                    )
                )
            if vocabulary.reading != compose_reading(vocabulary.spans):
                errors.append(
                    _issue(
                        f"{vocabulary_path}.reading",
                        "vocabulary_reading_alignment_mismatch",
                        "Vocabulary reading does not match its alignment units",
                        "error",
                    )
                )
            if vocabulary.romaji != compose_romaji(vocabulary.spans):
                errors.append(
                    _issue(
                        f"{vocabulary_path}.romaji",
                        "vocabulary_romaji_alignment_mismatch",
                        "Vocabulary romaji does not match its alignment units",
                        "error",
                    )
                )

    character_count = count_japanese_characters(book)
    if character_count < profile.character_count.min:
        errors.append(
            _issue(
                "scenes",
                "character_count_below_minimum",
                f"Japanese character count {character_count} is below {profile.character_count.min}",
                "error",
            )
        )
    elif character_count > profile.character_count.max:
        errors.append(
            _issue(
                "scenes",
                "character_count_above_maximum",
                f"Japanese character count {character_count} is above {profile.character_count.max}",
                "error",
            )
        )

    scene_count = len(book.scenes)
    if scene_count < profile.scene_count.min:
        errors.append(
            _issue(
                "scenes",
                "scene_count_below_minimum",
                f"Scene count {scene_count} is below {profile.scene_count.min}",
                "error",
            )
        )
    elif scene_count > profile.scene_count.max:
        errors.append(
            _issue(
                "scenes",
                "scene_count_above_maximum",
                f"Scene count {scene_count} is above {profile.scene_count.max}",
                "error",
            )
        )

    if len(book.lexical_exceptions) > profile.max_content_exceptions:
        errors.append(
            _issue(
                "lexical_exceptions",
                "too_many_lexical_exceptions",
                "Book exceeds the Level 0A lexical exception limit",
                "error",
            )
        )

    scene_ids = [scene.id for scene in book.scenes]
    for scene_id, count in Counter(scene_ids).items():
        if count > 1:
            errors.append(
                _issue("scenes", "duplicate_scene_id", f"Duplicate scene id: {scene_id}", "error")
            )

    named_speakers = [speaker for speaker in book.speakers if speaker != "narrator"]
    if len(named_speakers) > 4:
        warnings.append(
            _issue(
                "speakers",
                "too_many_named_characters",
                "More than four named characters requires a human clarity review",
                "warning",
            )
        )

    openings: list[tuple[str, str]] = []
    for scene_index, scene in enumerate(book.scenes):
        scene_path = f"scenes[{scene_index}]"
        if profile.require_visual_support and not scene.visual_zh_tw.strip():
            errors.append(
                _issue(
                    f"{scene_path}.visual_zh_tw",
                    "missing_visual_support",
                    "Scene requires a visible action or location brief",
                    "error",
                )
            )
        elif not any(
            cue in scene.visual_zh_tw
            for cue in ("裡", "內", "外", "上", "下", "旁", "前", "後", "走", "看", "指", "拿", "坐", "站")
        ):
            warnings.append(
                _issue(
                    f"{scene_path}.visual_zh_tw",
                    "visual_cue_needs_review",
                    "Scene brief may lack a visible action or location cue",
                    "warning",
                )
            )

        if len(scene.lines) > profile.max_lines_per_scene:
            errors.append(
                _issue(
                    f"{scene_path}.lines",
                    "too_many_lines_in_scene",
                    f"Scene exceeds {profile.max_lines_per_scene} lines",
                    "error",
                )
            )
        line_ids = [line.id for line in scene.lines]
        for line_id, count in Counter(line_ids).items():
            if count > 1:
                errors.append(
                    _issue(
                        f"{scene_path}.lines",
                        "duplicate_line_id",
                        f"Duplicate line id: {line_id}",
                        "error",
                    )
                )

        if scene.lines and profile.warn_repeated_scene_openings:
            openings.append((scene_path, _first_sentence(scene.lines[0])))
        for line_index, line in enumerate(scene.lines):
            line_path = f"{scene_path}.lines[{line_index}]"
            if book.schema_version == 3:
                errors.extend(_validate_alignment_units(line.spans, f"{line_path}.spans"))
                if line.spoken != compose_spoken_text(line.spans):
                    errors.append(
                        _issue(
                            f"{line_path}.spoken",
                            "line_spoken_alignment_mismatch",
                            "Line spoken text does not match its alignment units",
                            "error",
                        )
                    )
                if line.romaji != compose_romaji(line.spans):
                    errors.append(
                        _issue(
                            f"{line_path}.romaji",
                            "line_romaji_alignment_mismatch",
                            "Line romaji does not match its alignment units",
                            "error",
                        )
                    )
            if profile.require_romaji:
                if line.romaji is None or not line.romaji.strip():
                    errors.append(
                        _issue(
                            line_path,
                            "romaji_required",
                            "Canonical romaji is required",
                            "error",
                        )
                    )
                elif ROMAJI_PATTERN.fullmatch(line.romaji) is None:
                    errors.append(
                        _issue(
                            line_path,
                            "romaji_format_invalid",
                            (
                                "Romaji contains characters outside the "
                                f"{profile.romanization_system} contract"
                            ),
                            "error",
                        )
                    )
            if profile.require_kanji_readings and any(
                _contains_kanji(span.text) and not span.reading for span in line.spans
            ):
                errors.append(
                    _issue(
                        line_path,
                        "kanji_reading_required",
                        "Every span containing kanji requires a reading",
                        "error",
                    )
                )
            if line.speaker not in book.speakers:
                errors.append(
                    _issue(
                        f"{line_path}.speaker",
                        "undeclared_speaker",
                        f"Speaker is not declared by the book: {line.speaker}",
                        "error",
                    )
                )
            elif line.speaker not in profile.allowed_speakers:
                errors.append(
                    _issue(
                        f"{line_path}.speaker",
                        "speaker_not_allowed",
                        f"Speaker is not allowed at Level {profile.id}: {line.speaker}",
                        "error",
                    )
                )
            if profile.require_translation and not line.translation_zh_tw.strip():
                errors.append(
                    _issue(
                        f"{line_path}.translation_zh_tw",
                        "translation_required",
                        "Traditional Chinese translation is required",
                        "error",
                    )
                )
            if line.translation_zh_tw.strip() == line.display_text.strip():
                warnings.append(
                    _issue(
                        f"{line_path}.translation_zh_tw",
                        "translation_matches_japanese",
                        "Translation is identical to the Japanese display text",
                        "warning",
                    )
                )
            if len(named_speakers) > 1 and any(
                pronoun in line.display_text for pronoun in ("彼", "彼女", "あの人")
            ):
                warnings.append(
                    _issue(
                        line_path,
                        "pronoun_ambiguity",
                        "Pronoun may be ambiguous with multiple named characters",
                        "warning",
                    )
                )
            line_classifications, line_issues = _classify_line(
                line=line,
                path=line_path,
                scene_id=scene.id,
                book=book,
                profile=profile,
            )
            classifications.extend(line_classifications)
            errors.extend(line_issues)

    for index in range(len(openings) - 2):
        window = openings[index : index + 3]
        if window[0][1] and len({opening for _, opening in window}) == 1:
            warnings.append(
                _issue(
                    window[0][0],
                    "repeated_scene_opening",
                    "Three consecutive scenes begin with the same sentence",
                    "warning",
                )
            )

    issue_key = lambda issue: (issue.path, issue.code, issue.message)
    token_key = lambda item: (item.path, item.surface, item.lemma, item.category)
    return ValidationReport(
        errors=tuple(sorted(errors, key=issue_key)),
        warnings=tuple(sorted(warnings, key=issue_key)),
        tokens=tuple(sorted(classifications, key=token_key)),
    )
