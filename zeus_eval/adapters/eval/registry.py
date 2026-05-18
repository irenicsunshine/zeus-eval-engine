# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/adapters/eval/registry.py
from zeus_eval.adapters.eval.base_eval import BaseEval
from zeus_eval.adapters.eval.g_eval import GEval
from zeus_eval.datamodel.eval import EvalConfigType
from zeus_eval.utils.exhaustive_error import raise_exhaustive_enum_error


def eval_adapter_from_type(eval_config_type: EvalConfigType) -> type[BaseEval]:
    match eval_config_type:
        case EvalConfigType.g_eval:
            return GEval
        case EvalConfigType.llm_as_judge:
            # Also implemented by GEval
            return GEval
        case _:
            # type checking will catch missing cases
            raise_exhaustive_enum_error(eval_config_type)
