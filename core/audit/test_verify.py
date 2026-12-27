from verify import BASE,verify,Path,sha256,json,tempfile
src=next((BASE/'runs').glob('*/report.json'))
with tempfile.TemporaryDirectory() as tmp:
    for mode,why in [('proof','certificate mismatch'),('interval','interval 1'),('reference','table 1'),('digest','report digest')]:
        doc=json.loads(src.read_bytes())
        if mode=='interval': doc['rows'][0]['upper']='0'
        if mode=='reference': doc['rows'][0]['max_error']='0'
        raw=json.dumps(doc).encode()
        key=sha256(raw).hexdigest()
        folder=Path(tmp)/key
        folder.mkdir(exist_ok=True)
        (folder/'report.json').write_bytes(raw+(b' ' if mode=='digest' else b''))
        (folder/'Li.lean').write_text('import Init')
        try: verify(key,Path(tmp))
        except ValueError as e:
            assert str(e)==why,str(e)
            print('Rejected',mode)
        else: raise AssertionError(mode)
