"""Check answer-like claims and equivalent expressions before any tutor text is public."""
import re
from decimal import InvalidOperation
from fractions import Fraction
from app.verify import normalize,equal

_CONTEXT=re.compile(r"(?:=|equals?\b|answer(?:s)?(?:\s+(?:is|are))?|roots?(?:\s+(?:is|are))?|so\s+[a-z]\s+is|therefore|उत्तर|जवाब|होग[ाे]|होंगे|javab|jawab)",re.I)
_ATOM=re.compile(r"[-+*/.()\d\s]+")
_NUMBER=re.compile(r"(?<!\w)[+-]?\d+(?:\.\d+)?(?:\s*/\s*[+-]?\d+(?:\.\d+)?)?(?!\w)")
def compact(s): return re.sub(r"\s+","",normalize(s)).lower().strip("$.")

def forbidden(ref,diag,level):
    if level>=7: return []
    items=list(ref.answers)
    if level<6 and diag.correct_step_text:
        items.append(diag.correct_step_text)
        if "=" in diag.correct_step_text: items.append(diag.correct_step_text.rsplit("=",1)[1])
    return [x for x in items if x]

def rational(s):
    try:
        v=s.replace("(","").replace(")","").strip()
        parts=v.split("/")
        if len(parts)==2: return Fraction(parts[0].strip())/Fraction(parts[1].strip())
        return Fraction(v)
    except (ValueError,ZeroDivisionError,InvalidOperation): return None

def leaks(message,items):
    norm=normalize(message.replace("$",""))
    target=[compact(v) for v in items]
    entire=compact(message)
    for item in target:
        if item==entire: return True
        if any(ch.isalpha() or ch=="±" for ch in item) and len(item)>2 and item in entire: return True
    nums={v for item in items if (v:=rational(normalize(item))) is not None}
    claims=[norm[m.end():] for m in _CONTEXT.finditer(norm)]
    if norm.strip() and norm.strip()[0] in "-+(0123456789": claims.append(norm)
    claims.extend(m.group(1) for m in re.finditer(r"([+-]?\d+(?:[./]\d+)?)\s*(?:होगा|होंगे|है\b)",norm))
    for tail in claims:
        tail=re.sub(r"^[\s,:]*(?:(?:is|are|है|होगा|हैं)\s+)?(?:[a-z]\s*=\s*)?","",tail)
        atom=_ATOM.match(tail)
        if not atom: continue
        candidate=atom[0].strip().rstrip(".,").strip()
        if candidate and (rational(candidate) in nums or any(equal(candidate,str(n)) is True for n in nums)): return True
        for match in _NUMBER.finditer(candidate):
            if rational(match[0]) in nums: return True
    return False

def borderline(message,items):
    numbers={rational(normalize(i)) for i in items}
    return any(rational(m[0]) in numbers for m in _NUMBER.finditer(normalize(message)))

def lint(msg,level,lang):
    cap=[40,40,60,60,120,80,80,1000][level]
    if len(msg.split())>cap or not 1<=msg.count("?")<=(2 if level==4 else 1): return False
    if re.search(r"(?im)^\s*#|[{}]\s*\"|\b(obviously|simply|easy|just)\b",msg): return False
    if sum(ord(c)>=0x1f300 for c in msg)>1: return False
    if lang=="hi":
        letters=[c for c in msg if c.isalpha()]
        if sum("\u0900"<=c<="\u097f" for c in letters)<.3*max(1,len(letters)): return False
    return True
