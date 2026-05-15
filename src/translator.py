from abc import ABC, abstractmethod
from typing import Optional

LANG_NAMES = {
    "zh": "中文",
    "en": "English",
    "ja": "日本語",
    "ko": "한국어",
    "fr": "Français",
    "de": "Deutsch",
    "es": "Español",
}


class BaseTranslator(ABC):
    @abstractmethod
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        ...

    def is_loaded(self) -> bool:
        return True


class HunyuanMTTranslator(BaseTranslator):
    def __init__(self, model_path: str, n_ctx: int = 2048, n_threads: int = 4):
        self.model_path = model_path
        self.n_ctx = n_ctx
        self.n_threads = n_threads
        self._model = None
        self._load_error: Optional[str] = None

    def is_loaded(self) -> bool:
        return self._model is not None

    def load(self):
        import os
        if not os.path.exists(self.model_path):
            self._load_error = f"模型文件不存在: {self.model_path}"
            return
        try:
            from llama_cpp import Llama
            self._model = Llama(
                model_path=self.model_path,
                n_ctx=self.n_ctx,
                n_threads=self.n_threads,
                verbose=False,
            )
        except Exception as e:
            self._load_error = str(e)

    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        if not self.is_loaded():
            if self._load_error:
                return f"[模型加载失败] {self._load_error}"
            return "[模型尚未加载]"

        src_name = LANG_NAMES.get(source_lang, source_lang)
        tgt_name = LANG_NAMES.get(target_lang, target_lang)

        prompt = (
            f"<|im_start|>system\n"
            f"你是一个专业的翻译助手。将用户输入的{src_name}翻译成{tgt_name}。"
            f"只输出译文，不要有任何解释或额外内容。<|im_end|>\n"
            f"<|im_start|>user\n{text}<|im_end|>\n"
            f"<|im_start|>assistant\n"
        )

        try:
            result = self._model(
                prompt,
                max_tokens=512,
                temperature=0.1,
                top_p=0.9,
                stop=["<|im_end|>", "<|im_start|>"],
            )
            output = result["choices"][0]["text"].strip()
            return output
        except Exception as e:
            return f"[翻译错误] {e}"

    def unload(self):
        self._model = None
        self._load_error = None


class HunyuanAPITranslator(BaseTranslator):
    def __init__(self, secret_id: str, secret_key: str, region: str = "ap-guangzhou"):
        self.secret_id = secret_id
        self.secret_key = secret_key
        self.region = region

    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        if not self.secret_id or not self.secret_key:
            return "[API 密钥未配置]"
        try:
            from tencentcloud.common import credential
            from tencentcloud.hunyuan.v20230901 import hunyuan_client, models

            cred = credential.Credential(self.secret_id, self.secret_key)
            client = hunyuan_client.HunyuanClient(cred, self.region)

            src_name = LANG_NAMES.get(source_lang, source_lang)
            tgt_name = LANG_NAMES.get(target_lang, target_lang)

            req = models.ChatCompletionsRequest()
            req.Model = "hunyuan-translation"
            req.Messages = [
                {"Role": "system", "Content": f"将以下{src_name}翻译为{tgt_name}。只输出译文。"},
                {"Role": "user", "Content": text},
            ]
            resp = client.ChatCompletions(req)
            return resp.Choices[0].Message.Content
        except Exception as e:
            return f"[API 错误] {e}"


class TranslatorRouter:
    def __init__(self, engine: str = "local", model_path: str = "",
                 secret_id: str = "", secret_key: str = ""):
        self.engine = engine
        self._model_path = model_path
        self._secret_id = secret_id
        self._secret_key = secret_key
        self.translator = self._create_translator()

    def _create_translator(self) -> BaseTranslator:
        if self.engine == "local":
            return HunyuanMTTranslator(model_path=self._model_path)
        elif self.engine == "api":
            return HunyuanAPITranslator(
                secret_id=self._secret_id,
                secret_key=self._secret_key,
            )
        else:
            raise ValueError(f"Unknown engine: {self.engine}")

    def switch_engine(self, engine: str, **kwargs):
        self.engine = engine
        if "model_path" in kwargs:
            self._model_path = kwargs["model_path"]
        if "secret_id" in kwargs:
            self._secret_id = kwargs["secret_id"]
        if "secret_key" in kwargs:
            self._secret_key = kwargs["secret_key"]
        old = self.translator
        if hasattr(old, 'unload'):
            old.unload()
        self.translator = self._create_translator()
        if engine == "local" and isinstance(self.translator, HunyuanMTTranslator):
            self.translator.load()

    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        return self.translator.translate(text, source_lang, target_lang)


def detect_language(text: str) -> str:
    if not text:
        return "en"
    cjk_count = 0
    kana_count = 0
    for ch in text:
        cp = ord(ch)
        if 0x4E00 <= cp <= 0x9FFF or 0x3400 <= cp <= 0x4DBF:
            cjk_count += 1
        elif 0x3040 <= cp <= 0x309F or 0x30A0 <= cp <= 0x30FF:
            kana_count += 1
    if kana_count > 0:
        return "ja"
    if cjk_count / len(text) > 0.15:
        return "zh"
    return "en"
