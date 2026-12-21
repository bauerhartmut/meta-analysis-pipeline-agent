import zipfile,re,io,xml.etree.ElementTree as E
def blaetter(b):
    z=zipfile.ZipFile(io.BytesIO(b)); N="{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    ss=["".join(t.text or "" for t in s.iter(N+"t")) for s in E.fromstring(z.read("xl/sharedStrings.xml"))] if "xl/sharedStrings.xml" in z.namelist() else []
    namen=[s.get("name") for s in E.fromstring(z.read("xl/workbook.xml")).iter(N+"sheet")]
    fs=sorted((n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml",n)),key=lambda n:int(re.search(r"\d+",n)[0]))
    for n,f in zip(namen,fs):
        out=[]
        for r in E.fromstring(z.read(f)).iter(N+"row"):
            d={}
            for c in r.iter(N+"c"):
                v=c.find(N+"v"); k=re.match("[A-Z]+",c.get("r"))[0]
                x=ss[int(v.text)] if c.get("t")=="s" and v is not None else v.text if v is not None else "".join(t.text or "" for t in c.iter(N+"t"))
                if x: d[k]=x
            if d: out.append(d)
        yield n,out
