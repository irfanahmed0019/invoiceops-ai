import pytest
from app.extraction import local_extractor as le


def test_no_remote_local_model_url(monkeypatch):
    monkeypatch.setenv('LOCAL_LLM_URL', 'https://example.com')
    with pytest.raises(ValueError, match='loopback'):
        le.extract_local('invoice')


def test_local_missing_and_evidence(monkeypatch):
    import json
    values = {k: None for k in le.FIELDS}
    values['invoice_number'] = 'A123'
    values['total'] = '118.00'
    class Reply:
        def raise_for_status(self): pass
        def json(self): return {'choices': [{'message': {'content': json.dumps(values)}}]}
    monkeypatch.setattr(le.httpx, 'post', lambda *a, **kw: Reply())
    out = le.extract_local('Invoice Number: A123\nTotal 118.00')
    assert out.invoice_number.evidence == 'Invoice Number: A123'
    assert out.total.evidence == 'Total 118.00'
    assert out.vendor_name.status == 'missing' and out.vendor_name.value is None
