"""Deterministic 0-100 JD/resume score. The LLM explains a match; this number ranks it."""

import re
from datetime import date

from jd_match.schema import CandidateResume, JobDescription

WEIGHTS = {"must_have": 60, "nice_to_have": 15, "experience": 25}
UNVALIDATED_CREDIT = 0.5  # a skill only listed, with no evidence in jobs/projects


def _months(text, default):
    """'2018-01' / 'Jan 2018' / '2018' / 'Present' -> absolute month index."""
    m = re.search(r"(\d{4})(?:-(\d{1,2}))?", text or "")
    if not m:
        return default
    return int(m.group(1)) * 12 + int(m.group(2) or 1) - 1


def total_years(cv: CandidateResume) -> float:
    """Years covered by work history, merging overlapping roles so concurrent jobs aren't double-counted."""
    today = date.today().year * 12 + date.today().month - 1
    spans = sorted(
        (start, max(start, _months(job.EndDate, today)))
        for job in cv.Work_Experience
        if (start := _months(job.StartDate, None)) is not None
    )
    months, cur_start, cur_end = 0, None, None
    for start, end in spans:
        if cur_end is None or start > cur_end:
            months += (cur_end - cur_start) if cur_start is not None and cur_end is not None else 0
            cur_start, cur_end = start, end
        else:
            cur_end = max(cur_end, end)
    months += (cur_end - cur_start) if cur_start is not None and cur_end is not None else 0
    return round(months / 12, 1)


def score(jd: JobDescription, cv: CandidateResume) -> dict:
    # ponytail: exact case-insensitive skill-name match; add an alias table or LLM equivalence if real JDs show misses
    have = {}
    for s in cv.Skills.Technical_Skills + cv.Skills.Non_Technical_Skills:
        key = s.name.strip().lower()
        have[key] = max(have.get(key, 0), 1.0 if s.validated else UNVALIDATED_CREDIT)

    jd_skills = jd.Skills.Technical_Skills + jd.Skills.Non_Technical_Skills
    must = [s.name for s in jd_skills if s.requirement == "Must Have"]
    nice = [s.name for s in jd_skills if s.requirement != "Must Have"]

    def coverage(names):
        return sum(have.get(n.strip().lower(), 0) for n in names) / len(names) if names else 1.0

    years = total_years(cv)
    required = jd.Requirements.minYearsExperienceRequired
    breakdown = {
        "must_have": coverage(must),
        "nice_to_have": coverage(nice),
        "experience": min(years / required, 1.0) if required > 0 else 1.0,
    }
    return {
        "score": round(sum(WEIGHTS[k] * v for k, v in breakdown.items())),
        "missing_must_haves": [n for n in must if n.strip().lower() not in have],
        "years_experience": years,
        "breakdown": {k: round(v, 2) for k, v in breakdown.items()},
    }


if __name__ == "__main__":
    import copy
    from jd_match.schema import EXAMPLE_CV, EXAMPLE_JD

    jd = JobDescription(**EXAMPLE_JD)
    good = score(jd, CandidateResume(**EXAMPLE_CV))
    assert good["missing_must_haves"] == [], good
    assert good["score"] >= 80, good  # has every must-have, validated, and enough years

    weak_cv = copy.deepcopy(EXAMPLE_CV)
    weak_cv["Skills"]["Technical Skills"] = [s for s in weak_cv["Skills"]["Technical Skills"] if s["name"] != "AWS"]
    weak = score(jd, CandidateResume(**weak_cv))
    assert weak["missing_must_haves"] == ["AWS"], weak
    assert weak["score"] < good["score"], (weak, good)

    # Overlapping roles must not double-count: 2018-2020 + 2019-2021 = 3 years, not 4.
    overlap_cv = copy.deepcopy(EXAMPLE_CV)
    overlap_cv["Work Experience"] = [
        {"Job Title": "A", "Company": "X", "StartDate": "2018-01", "EndDate": "2020-01"},
        {"Job Title": "B", "Company": "Y", "StartDate": "Jan 2019", "EndDate": "2021-01"},
    ]
    assert total_years(CandidateResume(**overlap_cv)) == 3.0

    print("scoring OK:", good["score"], "vs", weak["score"])
