import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from translator import BaseTranslator, HunyuanMTTranslator, TranslatorRouter


def test_base_translator_is_abstract():
    try:
        t = BaseTranslator()
        assert False, "Should not instantiate abstract class"
    except TypeError:
        pass


def test_hunyuan_mt_translator_missing_model():
    model_path = os.path.join(os.path.dirname(__file__), "nonexistent.gguf")
    t = HunyuanMTTranslator(model_path=model_path)
    assert not t.is_loaded()


def test_translator_router_selects_local():
    router = TranslatorRouter(engine="local", model_path="/fake/model.gguf")
    assert isinstance(router.translator, HunyuanMTTranslator)


def test_language_detect_chinese():
    from translator import detect_language
    assert detect_language("你好世界") == "zh"
    assert detect_language("Hello world") == "en"
    assert detect_language("今日は") == "ja"
    assert detect_language("こんにちは世界") == "ja"
