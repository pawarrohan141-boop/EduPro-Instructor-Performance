"""Shared EduPro analytics. Ratings use a declared 0–5 scale."""
from pathlib import Path
import pandas as pd
import numpy as np

FIELDS = {
    "Teachers": ["TeacherID","TeacherName","Age","Gender","Expertise","YearsOfExperience","TeacherRating"],
    "Courses": ["CourseID","CourseName","CourseCategory","CourseLevel","CourseRating"],
    "Transactions": ["TransactionID","CourseID","TeacherID"],
}

def read_tables(folder=None, workbook=None):
    if workbook is not None:
        return pd.read_excel(workbook, sheet_name=list(FIELDS), dtype={k: str for k in ["TeacherID","CourseID","TransactionID"]})
    folder = Path(folder or Path(__file__).parent / "data")
    return {name: pd.read_csv(folder / (name + ".csv"), dtype={k: str for k in ["TeacherID","CourseID","TransactionID"]}) for name in FIELDS}

def prepare(tables):
    clean = {}
    for name, fields in FIELDS.items():
        if name not in tables or not set(fields).issubset(tables[name].columns):
            raise ValueError(f"{name} must contain {', '.join(fields)}")
        df = tables[name][fields].copy()
        if df.isna().any().any():
            raise ValueError(f"{name} contains missing required values")
        key = fields[0]
        df[key] = df[key].astype(str).str.strip()
        if df[key].eq("").any() or df[key].duplicated().any():
            raise ValueError(f"{name} requires unique, nonempty {key}")
        for col in ["TeacherID","CourseID"]:
            if col in df:
                df[col] = df[col].astype(str).str.strip()
        clean[name] = df
    t,c,x = (clean[n] for n in FIELDS)
    for df, cols in [(t,["Age","YearsOfExperience","TeacherRating"]),(c,["CourseRating"])]:
        for col in cols:
            df[col] = pd.to_numeric(df[col], errors="raise")
            if not np.isfinite(df[col]).all() or (df[col] < 0).any():
                raise ValueError(f"Invalid {col}")
            if col.endswith("Rating") and (df[col] > 5).any():
                raise ValueError(f"{col} must be on the 0–5 scale")
    if not x.TeacherID.isin(t.TeacherID).all() or not x.CourseID.isin(c.CourseID).all():
        raise ValueError("Transactions contain unmatched teacher or course IDs")
    # One row per observed teacher-course pair. Transaction rows count enrollments.
    pairs = x.groupby(["TeacherID","CourseID"], as_index=False).size().rename(columns={"size":"Enrollments"})
    pairs = pairs.merge(t, on="TeacherID", validate="many_to_one").merge(c, on="CourseID", validate="many_to_one")
    return t,c,x,pairs

def tier(r):
    return "High" if r >= 4.5 else "Mid" if r >= 3.5 else "Low"

def filter_pairs(pairs, expertise=None, category=None, level=None, rating=(0,5)):
    p = pairs.copy()
    for col, val in [("Expertise",expertise),("CourseCategory",category),("CourseLevel",level)]:
        if val:
            p = p[p[col].isin(val)]
    return p[p.TeacherRating.between(*rating)].copy()

def leaderboard(p):
    if p.empty:
        return pd.DataFrame(columns=["TeacherID","TeacherName","Expertise","TeacherRating","YearsOfExperience","Courses","Enrollments","MeanCourseRating"])
    return p.groupby(["TeacherID","TeacherName","Expertise","TeacherRating","YearsOfExperience"], as_index=False).agg(
        Courses=("CourseID","nunique"), Enrollments=("Enrollments","sum"), MeanCourseRating=("CourseRating","mean")
    ).sort_values(["TeacherRating","Courses"], ascending=False)

def correlation(a,b):
    a,b = pd.Series(a),pd.Series(b)
    if len(a)<3 or a.nunique()<2 or b.nunique()<2:
        return float("nan")
    return float(a.corr(b))

def kpis(p):
    if p.empty:
        return {"Average teacher rating":float("nan"),"Average course rating":float("nan"),
                "Rating consistency index":float("nan"),"Experience impact score":float("nan"),
                "Enrollment influence ratio":float("nan")}
    teachers = p.drop_duplicates("TeacherID")
    courses = p.drop_duplicates("CourseID")
    high = p[p.TeacherRating >= 4.5].Enrollments.sum()
    rest = p[p.TeacherRating < 4.5].Enrollments.sum()
    nh = p.loc[p.TeacherRating >= 4.5,"TeacherID"].nunique()
    nr = p.loc[p.TeacherRating < 4.5,"TeacherID"].nunique()
    ratio = (high/nh)/(rest/nr) if nh and nr and rest else float("nan")
    return {"Average teacher rating":teachers.TeacherRating.mean(),
            "Average course rating":courses.CourseRating.mean(),
            "Rating consistency index":1-p.CourseRating.std(ddof=0)/2.5,
            "Experience impact score":correlation(teachers.YearsOfExperience,teachers.TeacherRating),
            "Enrollment influence ratio":ratio}
