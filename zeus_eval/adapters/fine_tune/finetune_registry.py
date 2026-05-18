# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/adapters/fine_tune/finetune_registry.py
from typing import Type

from zeus_eval.adapters.fine_tune.base_finetune import BaseFinetuneAdapter
from zeus_eval.adapters.fine_tune.fireworks_finetune import FireworksFinetune
from zeus_eval.adapters.fine_tune.openai_finetune import OpenAIFinetune
from zeus_eval.adapters.fine_tune.together_finetune import TogetherFinetune
from zeus_eval.adapters.fine_tune.vertex_finetune import VertexFinetune
from zeus_eval.adapters.ml_model_list import ModelProviderName

finetune_registry: dict[ModelProviderName, Type[BaseFinetuneAdapter]] = {
    ModelProviderName.openai: OpenAIFinetune,
    ModelProviderName.fireworks_ai: FireworksFinetune,
    ModelProviderName.together_ai: TogetherFinetune,
    ModelProviderName.vertex: VertexFinetune,
}
