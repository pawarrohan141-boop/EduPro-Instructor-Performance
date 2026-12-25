from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px
from analytics import read_tables, prepare, filter_pairs, leaderboard, kpis, correlation, tier

st.set_page_config(page_title="EduPro Quality", layout="wide")
st.title("EduPro instructor and course quality")
st.caption("Descriptive analytics · Ratings on a 0–5 scale")
uploaded = st.sidebar.file_uploader("Upload an Excel workbook", type=["xlsx"])
try:
    tables = read_tables(workbook=uploaded) if uploaded else read_tables()
    teachers, courses, transactions, pairs = prepare(tables)
except (ValueError, KeyError, OSError, ImportError) as exc:
    st.error(f"Unable to load data: {exc}")
    st.stop()
if not uploaded:
    st.info("Using the supplied EduPro workbook extract. Upload a replacement Excel workbook to refresh results.")
st.sidebar.header("Filters")
expertise = st.sidebar.multiselect("Instructor expertise", sorted(teachers.Expertise.unique()))
category = st.sidebar.multiselect("Course category", sorted(courses.CourseCategory.unique()))
level = st.sidebar.multiselect("Course level", sorted(courses.CourseLevel.unique()))
rating = st.sidebar.slider("Teacher rating range", 0.0, 5.0, (0.0,5.0), 0.1)
p = filter_pairs(pairs, expertise, category, level, rating)
if p.empty:
    st.warning("No instructor-course pairs match these filters.")
    st.stop()
metrics = kpis(p)
cols = st.columns(3)
for col, label in zip(cols, ["Average teacher rating","Average course rating","Rating consistency index"]):
    col.metric(label, f"{metrics[label]:.2f}")
cols = st.columns(2)
for col, label in zip(cols, ["Experience impact score","Enrollment influence ratio"]):
    v = metrics[label]
    col.metric(label, f"{v:.2f}" if pd.notna(v) else "N/A")
st.caption("Consistency uses observed teacher–course pairs. Experience impact is Pearson r. Enrollment ratio compares mean enrollments per high-rated teacher with all other teachers.")
board = leaderboard(p)
tab1,tab2,tab3,tab4 = st.tabs(["Leaderboard","Experience","Course quality","Expertise"])
with tab1:
    st.subheader("Instructor performance leaderboard")
    st.caption("Sorted by teacher rating, then number of distinct courses. Ratings are supplied by the workbook.")
    st.dataframe(board, use_container_width=True, hide_index=True)
    st.download_button("Download filtered leaderboard", board.to_csv(index=False), "leaderboard.csv", "text/csv")
    p2 = p.assign(Tier=p.TeacherRating.map(tier))
    st.plotly_chart(px.box(p2,x="Tier",y="CourseRating",category_orders={"Tier":["Low","Mid","High"]},points="all"), use_container_width=True)
    st.plotly_chart(px.bar(p2.groupby("Tier",as_index=False).Enrollments.sum(),x="Tier",y="Enrollments"),use_container_width=True)
with tab2:
    st.subheader("Experience and ratings")
    st.write("Instructor profile")
    st.dataframe(board[["YearsOfExperience","TeacherRating"]].describe())
    st.plotly_chart(px.histogram(board,x="TeacherRating",nbins=15),use_container_width=True)
    st.plotly_chart(px.histogram(p.drop_duplicates("TeacherID"),x="Age",nbins=12),use_container_width=True)
    st.plotly_chart(px.scatter(board,x="YearsOfExperience",y="TeacherRating",color="Expertise",hover_name="TeacherName"),use_container_width=True)
    st.plotly_chart(px.scatter(p,x="YearsOfExperience",y="CourseRating",color="Expertise",hover_name="CourseName"),use_container_width=True)
    st.write("Teacher rating versus course rating Pearson r", correlation(p.TeacherRating,p.CourseRating))
    st.dataframe(board.assign(ExperienceBand=pd.cut(board.YearsOfExperience,[0,5,10,15,100],include_lowest=True)).groupby("ExperienceBand",observed=True).TeacherRating.agg(["mean","count"]))
with tab3:
    st.subheader("Course quality by category and level")
    unique = p.drop_duplicates("CourseID")
    heat = unique.pivot_table(index="CourseCategory",columns="CourseLevel",values="CourseRating",aggfunc="mean")
    st.plotly_chart(px.imshow(heat, zmin=0,zmax=5,aspect="auto",color_continuous_scale="Viridis"),use_container_width=True)
    st.write("Gender and course level · distinct teacher–course pairs")
    st.dataframe(pd.crosstab(p.Gender,p.CourseLevel))
    st.dataframe(unique.groupby(["CourseCategory","CourseLevel"]).CourseRating.agg(["mean","count"]))
with tab4:
    st.subheader("Expertise and course quality")
    st.plotly_chart(px.box(p,x="Expertise",y="CourseRating",points="all"),use_container_width=True)
    st.dataframe(p.groupby("Expertise").agg(Teachers=("TeacherID","nunique"),Pairs=("CourseID","size"),MeanCourseRating=("CourseRating","mean"),RatingSpread=("CourseRating","std"),Enrollments=("Enrollments","sum")))
    st.caption("Small groups and shared courses can distort comparisons. Review evidence before making training decisions.")
