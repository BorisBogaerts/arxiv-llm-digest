
import json
import logging

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from domain import paper_evaluation, paper_summary
from environment_vars import (
    ABSTRACT_EVALUATION_PROMPT,
    MAX_NEW_TOKENS,
    MODEL_NAME,
    PAPER_SUMMARY_PROMPT,
)

try:
    import torch_tensorrt  # type: ignore
    TORCH_TRT_AVAILABLE = True
except ImportError:
    TORCH_TRT_AVAILABLE = False

class llm_interface:
    ''' Basic LLM interface for text generation and processing. Specific agents have a has relationship with this class. '''
    def __init__(self):
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
        self.model = AutoModelForCausalLM.from_pretrained(
            MODEL_NAME,
            torch_dtype="auto",
            device_map="auto"
        )
        self.model = torch.compile(
            self.model.eval(),
            backend="torch_tensorrt" if TORCH_TRT_AVAILABLE else "inductor",
        )

    def __call__(self, prompt, thinking=False):
        messages = [
            {"role": "user", "content": prompt}
        ]
        with torch.no_grad():
            text = self.tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=thinking # Switches between thinking and non-thinking modes. Default is True.
            )
            model_inputs = self.tokenizer([text], return_tensors="pt").to(self.model.device)

            # conduct text completion
            generated_ids = self.model.generate(
                **model_inputs,
                max_new_tokens=MAX_NEW_TOKENS
            )
            output_ids = generated_ids[0][len(model_inputs.input_ids[0]):].tolist() 

            # parsing thinking content
            try:
                # rindex finding 151668 (</think>)
                index = len(output_ids) - output_ids[::-1].index(151668)
            except ValueError:
                logging.debug("No thinking tags found in the output.")
                index = 0

            # thinking_content = self.tokenizer.decode(output_ids[:index], skip_special_tokens=True).strip("\n")
            content = self.tokenizer.decode(output_ids[index:], skip_special_tokens=True).strip("\n")
        return content




''' Singleton LLM instance for agents to use'''
llm = llm_interface()

class paper_filter_agent:
    ''' Agent that uses an LLM to judge whether to keep or discard a paper based on its abstract. '''
    def __init__(self):
        self.llm = llm
    
    def __call__(self, abstract: str, thinking=False) -> paper_evaluation | None:
        prompt = f"""
        {ABSTRACT_EVALUATION_PROMPT}
        Abstract: {abstract}
        """
        response = self.llm(prompt, thinking=thinking)
        json_start = response.find("{")
        json_end = response.rfind("}") + 1
        if json_start != -1 and json_end != -1:
            response = response[json_start:json_end]
        try:
            response = json.loads(response)
        except Exception:
            logging.error(f"Failed to parse LLM response as JSON. Response: {response}")
            return None
        try:
            return paper_evaluation(
                keep=response["keep"],
                category=response["category"],
                reason=response["reason"]
            )
        except KeyError:
            logging.error(f"Missing expected keys in LLM response. Response: {response}")
            return None 

class paper_summary_agent:
    ''' Agent that uses an LLM to generate a summary of a paper based on its abstract. '''
    def __init__(self):
        self.llm = llm
    
    def __call__(self, abstract: str) -> paper_summary | None:
        prompt = f"""
        {PAPER_SUMMARY_PROMPT}
        Abstract: {abstract}
        """
        response = self.llm(prompt, thinking=True)
        json_start = response.find("{")
        json_end = response.rfind("}") + 1
        if json_start != -1 and json_end != -1:
            response = response[json_start:json_end]
        try:
            response = json.loads(response)
        except Exception:
            logging.error(f"Failed to parse LLM response as JSON. Response: {response}")
            return None
        try:
            return paper_summary(
                bullet_points=response["bullet_points"]
            )
        except KeyError:
            logging.error(f"Missing expected keys in LLM response. Response: {response}")
            return None