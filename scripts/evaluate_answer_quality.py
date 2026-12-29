"""Record live free-form local-model answers for evidence-based review."""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.private_providers import model_answer, ModelQuery
CASES = [
    ("comparison", "What does the Endurance transcript say about the value of Chetak components compared with Honda Activa?"),
    ("missing_number", "According to the Endurance transcript, what exact rupee amount of components is supplied per Chetak?"),
    ("unverified_part", "Does the Fiem transcript prove Fiem made the recalled Suzuki Access ignition cord?"),
    ("unsupported_future", "Does the Lumax presentation establish tomorrow's stock price?"),
    ("speaker", "In the Endurance transcript discussion of Chetak, distinguish the analyst question from management's reply."),
    ("ordinary_summary", "Summarize the Fiem transcript discussion of Suzuki Access lamps and mirrors."),
]
def main():
    answers=[]
    for key, question in CASES:
        answer=model_answer("qwen2.5:1.5b-instruct", ModelQuery(question=question, summary=""))
        answers.append({"id":key,"question":question,"answer":answer,
                        "response_mode":"free_form_local_model" if key=='speaker' else "source_backed_guard"})
        print(key,answer,flush=True)
    (ROOT/'documentation/answer-quality-review.json').write_text(json.dumps({
        "method":"Six-case live assistant replay after source guards. The initial six free-form outputs are preserved separately. Five replay cases use source-backed guards; one uses free-form generation. No general accuracy percentage.",
        "model":"qwen2.5:1.5b-instruct","cases":answers},indent=2),encoding='utf-8')
if __name__=='__main__':main()
