# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/adapters/parsers/parser_registry.py
from zeus_eval.adapters.ml_model_list import ModelParserID
from zeus_eval.adapters.parsers.base_parser import BaseParser
from zeus_eval.adapters.parsers.r1_parser import R1ThinkingParser
from zeus_eval.utils.exhaustive_error import raise_exhaustive_enum_error


def model_parser_from_id(parser_id: ModelParserID | None) -> BaseParser:
    """
    Get a model parser from its ID.
    """
    match parser_id:
        case None:
            return BaseParser()
        case ModelParserID.r1_thinking:
            return R1ThinkingParser()
        case ModelParserID.optional_r1_thinking:
            return R1ThinkingParser(allow_missing_thinking=True)
        case _:
            raise_exhaustive_enum_error(parser_id)
