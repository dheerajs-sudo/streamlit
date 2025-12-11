import streamlit as st
import pandas as pd
import numpy as np
import altair as alt
from pathlib import Path


st.set_page_config(page_title="Student Analysis", layout="wide")

st.title("Student Performance Analysis")

DATA_PATH = Path(__file__).parent / "data" / "students.csv"


def load_data(uploaded_file):
	if uploaded_file is not None:
		try:
			df = pd.read_csv(uploaded_file)
		except Exception:
			df = pd.read_excel(uploaded_file)
		return df
	if DATA_PATH.exists():
		return pd.read_csv(DATA_PATH)
	return pd.DataFrame()


def compute_metrics(df):
	# identify subject columns (numeric)
	subject_cols = df.select_dtypes(include=[np.number]).columns.tolist()
	# exclude possible numeric non-subject like Age or ID if present
	non_subjects = [c for c in ["Age", "StudentID"] if c in subject_cols]
	subject_cols = [c for c in subject_cols if c not in non_subjects]

	df['Total'] = df[subject_cols].sum(axis=1)
	df['Average'] = df[subject_cols].mean(axis=1)

	def grade(avg):
		if avg >= 90:
			return 'A'
		if avg >= 80:
			return 'B'
		if avg >= 70:
			return 'C'
		if avg >= 60:
			return 'D'
		return 'F'

	df['Grade'] = df['Average'].apply(grade)

	# Pass if no subject below 40
	df['Result'] = np.where((df[subject_cols] < 40).any(axis=1), 'Fail', 'Pass')

	df['Rank'] = df['Average'].rank(method='min', ascending=False).astype(int)

	subject_stats = pd.DataFrame(
		{
			'Subject': subject_cols,
			'Average': df[subject_cols].mean().values,
			'Min': df[subject_cols].min().values,
			'Max': df[subject_cols].max().values,
		}
	)

	return df.sort_values('Rank'), subject_stats, subject_cols


st.sidebar.header("Data Source")
uploaded_file = st.sidebar.file_uploader("Upload CSV or Excel file with student scores", type=['csv', 'xlsx', 'xls'])
use_sample = st.sidebar.checkbox("Use sample data (provided)", value=True)

df = None
if uploaded_file is not None:
	df = load_data(uploaded_file)
	st.sidebar.success("Loaded uploaded file")
elif use_sample:
	df = load_data(None)
else:
	st.info("Upload a file or select sample data from the sidebar.")

if df is None or df.empty:
	st.warning("No data available. Add a CSV file with students and numeric subject columns, or enable sample data.")
else:
	# Ensure Name column exists
	if 'Name' not in df.columns and 'Student' in df.columns:
		df = df.rename(columns={'Student': 'Name'})

	st.subheader("Raw Data")
	st.dataframe(df)

	processed, subject_stats, subject_cols = compute_metrics(df.copy())

	st.subheader("Summary Metrics")
	col1, col2 = st.columns([2, 1])
	with col1:
		st.write("Top students by average")
		top_n = st.slider("Top N", min_value=3, max_value=min(20, len(processed)), value=5)
		st.dataframe(processed[['Name'] + subject_cols + ['Total', 'Average', 'Grade', 'Result', 'Rank']].head(top_n).reset_index(drop=True))

		chart = alt.Chart(processed.head(top_n)).mark_bar().encode(
			x=alt.X('Average:Q'),
			y=alt.Y('Name:N', sort='-x'),
			tooltip=['Name', 'Average', 'Total', 'Grade']
		).properties(height=300)
		st.altair_chart(chart, use_container_width=True)

	with col2:
		st.metric("Students", len(processed))
		st.metric("Passing", int((processed['Result'] == 'Pass').sum()))
		st.metric("Failing", int((processed['Result'] == 'Fail').sum()))

	st.subheader("Subject Statistics")
	st.dataframe(subject_stats)

	subj_chart = alt.Chart(subject_stats).mark_bar().encode(
		x='Average:Q',
		y=alt.Y('Subject:N', sort='-x'),
		tooltip=['Subject', 'Average', 'Min', 'Max']
	)
	st.altair_chart(subj_chart, use_container_width=True)

	st.subheader("Distribution of Averages")
	hist = alt.Chart(processed).mark_bar().encode(
		alt.X('Average:Q', bin=alt.Bin(maxbins=20)),
		y='count()',
		tooltip=['count()']
	).properties(height=200)
	st.altair_chart(hist, use_container_width=True)

	st.subheader("Download Processed Data")
	st.download_button("Download CSV", processed.to_csv(index=False).encode('utf-8'), file_name='students_processed.csv')

	st.write("---")
	st.caption("Expect the input CSV to have a `Name` column and numeric columns for subjects (e.g., Math, English).")