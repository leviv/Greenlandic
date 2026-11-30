import sys
from transformers import MarianMTModel, MarianTokenizer
m="Helsinki-NLP/opus-mt-kl-en"
tok=MarianTokenizer.from_pretrained(m); model=MarianMTModel.from_pretrained(m)
src=["Qujanaq, ajunngilanga.","Kalaallit Nunaanni najugaqarpunga.","Ullumi sila kissaqaaq.","Naalakkersuisut ataatsimiinnissaminnut aalajangiipput.","Illit qanoq ateqarpit?","Nuummut aallarniarpunga aqagu."]
b=tok(src,return_tensors="pt",padding=True)
out=model.generate(**b,num_beams=4,max_new_tokens=64)
for s,o in zip(src,tok.batch_decode(out,skip_special_tokens=True)): print(s,"=>",o)
print(sum(p.numel() for p in model.parameters()))
