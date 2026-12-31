"""Dependency-free document-wide extractive summaries, with page citations.

The summaries select actual passages; they are not free-form LLM generation.
Recruitment notices get topic-aware extraction, while other PDFs receive a
diverse set of representative passages across the selected documents.
"""
from collections import Counter, defaultdict
import re
from .retrieval import ENGLISH_STOP_WORDS

_SUMMARY_INTENT = re.compile(
    r"\b(?:summary|summari[sz](?:e|ing|ation)|summarise|summarize|overview|key (?:points|highlights|takeaways)|main points|gist)\b"
    r"|\b(?:what (?:is|are) (?:this|the) (?:pdf|document|file|notice) about|"
    r"explain (?:this|the) (?:pdf|document|file|notice)|tell me about (?:this|the) (?:pdf|document|file|notice))\b", re.I)

def is_summary_request(question):
    return bool(_SUMMARY_INTENT.search(question))

def document_pages(chunks):
    """Reconstruct page text from stored overlapping chunks, without re-upload."""
    groups = defaultdict(list)
    for chunk in chunks:
        groups[(chunk["doc_id"],chunk["page"])].append(chunk)
    pages = []
    for (_, _), group in groups.items():
        group.sort(key=lambda x:x["number"])
        words = []
        for chunk in group:
            nxt = chunk["text"].split()
            overlap = 0
            for length in range(min(len(words),len(nxt),80),0,-1):
                if words[-length:]==nxt[:length]:
                    overlap = length
                    break
            words.extend(nxt[overlap:])
        pages.append(dict(group[0],text=" ".join(words),kind="page_excerpt"))
    return pages

def _words(text):
    return [w for w in re.findall(r"\b[\w-]{3,}\b",text.lower()) if w not in ENGLISH_STOP_WORDS]

def _snippet(page, match, before=0, limit=70, stop=None):
    """Bounded contiguous excerpt, not an invented paraphrase."""
    text=page["text"]
    start=match.start()
    if before:
        previous=list(re.finditer(r"\S+",text[:start]))
        if previous:
            start=previous[max(0,len(previous)-before)].start()
    else:
        while start>0 and not text[start-1].isspace():
            start-=1
    tail=text[start:]
    if stop:
        tail_after=text[match.end():]
        ending=re.search(stop,tail_after,re.I)
        if ending:
            tail=text[start:match.end()+ending.start()]
    words=list(re.finditer(r"\S+",tail))
    clipped=False
    if len(words)>limit:
        tail=tail[:words[limit-1].end()]
        clipped=True
        # End at complete sentence when possible, but preserve tabular facts.
        boundaries=list(re.finditer(r"[.!?](?=\s+[A-Z])",tail))
        if boundaries and boundaries[-1].end()>=len(tail)*.72:
            tail=tail[:boundaries[-1].end()]
            clipped=False
    return dict(page,text=tail.strip().rstrip("*").strip(),score=0.0,kind="page_excerpt",excerpt_truncated=clipped)

def _anchor(pages, patterns, before=0, limit=70, stop=None):
    for pattern in patterns:
        for page in pages:
            found=re.search(pattern,page["text"],re.I)
            if found:
                return _snippet(page,found,before,limit,stop)
    return None

# Patterns prefer headings or high-signal phrases over incidental mentions.
# Each tuple: label, candidate anchors (ordered), words before, maximum words, stopping pattern.
TOPICS = [
    ("Recruitment / vacancies", [r"\b(?:invites|invite) applications for recruitment\b",
       r"\brecruitment of\s+\d[\d,]*\s+(?:administrative\s+)?(?:officers|posts|vacancies)\b",
       r"\bapplications are invited\b"], 13, 65, r"\b(?:please note the important dates|important dates\s*\(|vacancies\s*:|candidates should apply)"),
    ("Important dates", [r"\bimportant dates\s*\(tentative\)",r"\b(?:on\s*line|online) registration commences\b",r"\blast date for online registration\b"],0,105,r"\bcandidates should apply\b|\bvacancies\s*:"),
    ("Educational qualifications (generalist excerpt)", [r"\beducational qualification\s*\(as on[^)]*\)",r"\bgeneralist\s*:\s*a candidate must possess\b",r"\bminimum educational qualifications required\b"],0,92,r"\b(?:specialist\s*:|\d+\.\s*Age\b)"),
    ("Age limit & relaxation", [r"\bminimum age\s*:",r"\bage limit\s*:"],0,69,r"\b(?:3\s+)?Persons with Benchmark Disabilities\b"),
    ("Pay & benefits", [r"\bbasic pay of\b",r"\bemoluments\s*(?:&|and)\s*benefits\b",r"\bpay scale\s*:"],0,65,r"\b\d+\.\s*educational qualification\b"),
    ("Application fee", [r"\bapplication fee\s*\(non[\s-]*refundable\)",r"\bapplication fees?\s*[:/–-]\s*(?:rs\.?|₹)",r"\bintimation charges only\b"],0,67,r"\b\*?the transaction charge\b|\bfee/\s*intimation charges once paid\b"),
    ("Selection process", [r"\bselection procedure\s+phase[\s-]*i\b",r"\bphase[\s-]*i\s*:\s*preliminary examination",r"\bselection process\s*:"],0,75,r"\bS\.\s*No\s*Name of Test\b"),
    ("Interview / final selection", [r"\bphase[\s-]*iii\s*:\s*interview\b",r"\bfinal selection\s*[:\-]",r"\binterview\s+ratio\b"],0,65,None)
]

def is_recruitment(pages):
    opening=" ".join(p["text"][:6000] for p in pages[:2]).lower()
    return bool(re.search(r"\brecruitment\b|\bvacanc(?:y|ies)\b",opening)
                and re.search(r"\b(?:candidate|application|apply|officers|posts)\b",opening))

def _recruitment_sections(pages):
    rows=[]
    for label,patterns,before,limit,stop in TOPICS:
        hit=_anchor(pages,patterns,before,limit,stop)
        if hit and len(hit["text"].split())>=6:
            rows.append((label,hit))
    return rows

def _generic_sections(pages, count):
    # Score useful sentences with corpus-wide term frequency and prefer coverage.
    corpus=Counter(word for page in pages for word in set(_words(page["text"])))
    candidates=[]
    for index,page in enumerate(pages):
        sentences=re.split(r"(?<!\bDr\.)(?<!\bMr\.)(?<!\bMs\.)(?<!\bMrs\.)(?<!\bProf\.)(?<=[.!?])\s+",page["text"])
        for offset, sentence in enumerate(sentences):
            words=sentence.split()
            if len(words)<8:
                continue
            if len(words)>85:
                words=words[:85]
            text=" ".join(words)
            terms=set(_words(text))
            if not terms:
                continue
            importance=sum(corpus[t] for t in terms)/max(1,len(terms))
            quality=min(len(words),40)/40
            score=importance+quality+(0.35 if index==0 and offset<3 else 0)
            candidates.append((score,index,offset,terms,dict(page,text=text,score=0.0,kind="page_excerpt")))
    if not candidates:
        return [("Overview",dict(p,text=" ".join(p["text"].split()[:80]),score=0.0,kind="page_excerpt")) for p in pages[:count]]
    selected=[]
    used_pages=set()
    while len(selected)<count and candidates:
        def weight(row):
            redundant=max((len(row[3]&x[3])/max(1,len(row[3]|x[3])) for x in selected),default=0)
            return row[0]+(0.85 if row[1] not in used_pages else 0)-2.0*redundant
        row=max(candidates,key=weight)
        candidates.remove(row)
        if any(row[4]["text"]==x[4]["text"] for x in selected):
            continue
        selected.append(row)
        used_pages.add(row[1])
    selected.sort(key=lambda x:(x[1],x[2]))
    return [("Key passage",row[4]) for row in selected]

def summarize(chunks, max_sources=8):
    pages=document_pages(chunks)
    by_doc=defaultdict(list)
    for page in pages:
        by_doc[page["doc_id"]].append(page)
    queues=[]
    for doc_pages in by_doc.values():
        sections=_recruitment_sections(doc_pages) if is_recruitment(doc_pages) else []
        if not sections:
            sections=_generic_sections(doc_pages,max_sources)
        queues.append(sections)
    # Round-robin across documents so the first upload cannot dominate.
    chosen=[]
    while len(chosen)<max_sources and any(queues):
        for queue in queues:
            if queue and len(chosen)<max_sources:
                chosen.append(queue.pop(0))
    if not chosen:
        return None,[]
    answer=[]
    sources=[]
    for i,(label,hit) in enumerate(chosen,1):
        subtitle=label if len(by_doc)==1 else f'{label} — {hit["name"]}'
        answer.append(f"{i}. {subtitle}\n{hit['text']}"+(" …" if hit.get("excerpt_truncated") else "")+f" [{i}]")
        sources.append(dict(hit,topic=label))
    return "\n\n".join(answer),sources

# Intents for common recruitment-notice questions. Return a source excerpt,
# not a personal eligibility decision or an invented value.
_STREAMS = [
    ("I.T. Specialist",r"I\.?\s*T\.?\s+specialist|information technology specialist"),
    ("Data Analyst",r"data analyst"),
    ("Insurance Specialist",r"insurance specialist"),
    ("Legal Specialist",r"legal specialist"),
    ("Medical Specialist",r"medical specialist"),
    ("Accounts Specialist",r"accounts specialist"),
    ("Actuarial Specialist",r"actuarial specialist"),
    ("Agriculture Specialist",r"agriculture specialist"),
    ("Risk Management & Fraud Investigation Specialist",r"risk management\s*(?:&|and)\s*fraud investigation specialist"),
    ("Forensic Science Specialist",r"forensic science specialist"),
    ("Automobile Engineer",r"automobile engineer"),
    ("Marine & Aviation Engineer",r"marine\s*(?:&|and)\s*aviation engineer"),
    ("Risk Assessment Engineer",r"risk assessment engineer"),
    ("Generalist",r"generalist"),
]
_STREAM_END=r"\b\d{1,2}\s+(?:"+"|".join(p for _,p in _STREAMS)+r")\b"

_INTENTS = [
    (r"\b(?:salary|remuneration|pay scale|basic pay|emoluments|monthly pay|in.hand pay)\b", "Pay & benefits"),
    (r"\b(?:fees?|application cost|intimation charges)\b", "Application fee"),
    (r"\b(?:last date|deadline|closing date|registration date|exam date|application date|when (?:is|does|will).*(?:apply|register|exam))\b", "Important dates"),
    (r"\b(?:age limit|maximum age|minimum age|age relaxation|upper age|age criteria)\b", "Age limit & relaxation"),
    (r"\b(?:total vacancies|total seats|number of vacancies|how many (?:posts|vacancies|seats))\b", "Recruitment / vacancies"),
    (r"\b(?:selection (?:process|procedure|stages)|exam pattern|preliminary exam pattern)\b", "Selection process"),
]

def recruitment_evidence(question,chunks):
    pages=document_pages(chunks)
    # Only use targeted anchors for single-document searches. Standard
    # retrieval handles arbitrary questions and multiple documents.
    if len({p["doc_id"] for p in pages})!=1 or not is_recruitment(pages):
        return None,None
    if re.search(r"\b(?:eligib(?:le|ility)|qualification|degree|education|academic|marks|percentage)\b",question,re.I):
        for name,pattern in _STREAMS:
            if re.search(r"\b(?:"+pattern+r")\b",question,re.I):
                # Qualification rows have a textual degree after the stream;
                # numeric vacancy rows are deliberately excluded.
                hit=_anchor(pages,[r"\b\d{1,2}\s+(?:"+pattern+r")\s+(?=[A-Za-z])"],0,110,_STREAM_END)
                if hit:
                    hit["topic"]=name+" educational qualification"
                    return hit["text"],hit
        # Broad education requests point to general educational requirements;
        # do not claim personal eligibility.
        hit=_anchor(pages,TOPICS[2][1],0,92,TOPICS[2][4])
        if hit:
            return hit["text"],hit
    for pattern,topic in _INTENTS:
        if re.search(pattern,question,re.I):
            for candidate,patterns,before,limit,stop in TOPICS:
                if candidate==topic:
                    hit=_anchor(pages,patterns,before,limit,stop)
                    if hit:
                        return hit["text"],hit
    return None,None
