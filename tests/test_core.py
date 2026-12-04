"""Actual application guards; fixtures substitute only uninstalled AI components."""
from functools import partial
from types import SimpleNamespace
from unittest.mock import Mock
import json
import pytest
from asisten_hr.embeddings import check_tokens
from asisten_hr.retrieval import retrieve_with_scores
from asisten_hr.generation import make_generator
from asisten_hr.schemas import validate_answer
from asisten_hr.pipeline import ask
from frontend.app import build_app, render_result

tokenizer = SimpleNamespace(encode_ordinary=lambda text: text.split())

@pytest.fixture
def doc():
    return SimpleNamespace(page_content="Kutipan latihan tentang THR.", metadata={
        "chunk_id": "hr/1", "title": "Dokumen HR uji", "source_url": "Dokumen HR uji, halaman 5",
    })


@pytest.fixture
def store(doc):
    return SimpleNamespace(similarity_search_with_score=Mock(return_value=[(doc, .5)]))

def test_token_guard():
    check_tokens('word '*128,tokenizer)
    with pytest.raises(ValueError): check_tokens('word '*129,tokenizer)

@pytest.mark.parametrize('question,k',[('',3),(' '*10,3),('x'*1001,3),('q',0),('q',13),('q',True),('q',2.5)])
def test_invalid_retrieval(store,question,k):
    with pytest.raises(ValueError): retrieve_with_scores(question,store,tokenizer,k)
    store.similarity_search_with_score.assert_not_called()

def test_retrieval_only(store):
    result=ask('Kapan THR dibayar?',store,tokenizer)
    assert result['mode']=='retrieval_only' and result['status']=='not_generated' and 'answer' not in result
    store.similarity_search_with_score.assert_called_once_with('Kapan THR dibayar?',k=3)

@pytest.mark.parametrize('status,text,ids',[
    ('answered','x',[]),('answered','x',['unknown']),('answered','x',['hr/1']*2),
    ('insufficient_evidence','x',['hr/1']),('answered','   ',['hr/1'])])
def test_bad_citations(doc,status,text,ids):
    with pytest.raises(ValueError): validate_answer({'status':status,'answer':text,'citation_ids':ids},[doc])

def test_generation_budget_and_ui_escaping(store,doc):
    chain=SimpleNamespace(invoke=Mock(return_value={'status':'answered','answer':'[unsafe](https://example.org)','citation_ids':['hr/1']}))
    generate=make_generator(chain,max_calls=1)
    result=ask('question',store,tokenizer,generate)
    assert result['citations']==[doc.metadata]
    assert json.loads(chain.invoke.call_args.args[0]['context'])[0]['chunk_id']=='hr/1'
    assert '\\[' in render_result(result)
    with pytest.raises(RuntimeError): ask('question',store,tokenizer,generate)
    assert chain.invoke.call_count==1

def test_failed_inference_no_fallback(store):
    chain=SimpleNamespace(invoke=Mock(side_effect=TimeoutError))
    generate=make_generator(chain,max_calls=1)
    with pytest.raises(TimeoutError): ask('question',store,tokenizer,generate)
    with pytest.raises(RuntimeError): ask('question',store,tokenizer,generate)
    assert chain.invoke.call_count==1

def test_empty_evidence(store):
    store.similarity_search_with_score.return_value=[]
    generate=Mock()
    assert ask('question',store,tokenizer,generate)['status']=='insufficient_evidence'
    generate.assert_not_called()

def test_real_gradio_callback(store):
    import gradio as gr

    generate = Mock(return_value={"status": "answered", "answer": "Jawaban uji.", "citation_ids": ["hr/1"]})
    rag = partial(ask, store=store, tokenizer=tokenizer, generate=generate)
    demo = build_app(rag)
    try:
        assert isinstance(demo, gr.ChatInterface)
        assert "Dokumen HR uji, halaman 5" in demo.fn("Kapan THR dibayar?", [])
        assert "Jawaban belum bisa ditampilkan" in demo.fn("", [])
    finally:
        demo.close()
