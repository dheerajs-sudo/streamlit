import streamlit as st
import pandas as pd
import numpy as np
import altair as alt
import io

st.set_page_config(page_title='Student Analysis Dashboard', layout='wide')

st.title('Student Analysis Dashboard')
st.markdown('Upload a CSV containing student basic details and their scores across subjects. The app will compute totals, averages, grades, and provide visualizations and summaries.')

uploaded_file = st.file_uploader('Upload student CSV', type=['csv'])

# Helper: create sample data
def sample_data():
    df = pd.DataFrame([
        {'StudentID': 1, 'Name': 'Alice', 'Age': 15, 'Class': '10A', 'Math': 88, 'Physics': 92, 'Chemistry': 85, 'English': 78},
        {'StudentID': 2, 'Name': 'Bob',   'Age': 16, 'Class': '10A', 'Math': 67, 'Physics': 58, 'Chemistry': 72, 'English': 65},
        {'StudentID': 3, 'Name': 'Carol', 'Age': 15, 'Class': '10B', 'Math': 95, 'Physics': 98, 'Chemistry': 94, 'English': 90},
        {'StudentID': 4, 'Name': 'Dan',   'Age': 16, 'Class': '10B', 'Math': 42, 'Physics': 35, 'Chemistry': 48, 'English': 50},
        {'StudentID': 5, 'Name': 'Eve',   'Age': 15, 'Class': '10A', 'Math': 55, 'Physics': 60, 'Chemistry': 58, 'English': 62},
    ])
    return df

if uploaded_file is not None:
    try:
        df = pd.read_csv(uploaded_file)
    except Exception as e:
        st.error(f'Could not read CSV: {e}')
        st.stop()
else:
    st.info('No file uploaded — using sample data')
    df = sample_data()

st.subheader('Raw Data')
st.dataframe(df)

# Identify subject columns (numeric columns excluding common basic info)
basic_cols = set(['studentid','id','name','age','class','gender','roll'])
numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
subject_cols = [c for c in numeric_cols if c.lower() not in basic_cols]

if len(subject_cols) == 0:
    st.error('No numeric subject columns detected. Please upload a CSV that contains numeric score columns (subjects).')
    st.stop()

# Compute Total and Average
df['Total'] = df[subject_cols].sum(axis=1)
df['Average'] = df[subject_cols].mean(axis=1)

# Grade mapping
def grade_from_avg(avg):
    if avg >= 90:
        return 'A+'
    if avg >= 80:
        return 'A'
    if avg >= 70:
        return 'B'
    if avg >= 60:
        return 'C'
    if avg >= 50:
        return 'D'
    return 'F'

df['Grade'] = df['Average'].round(2).apply(grade_from_avg)

# Pass/Fail rule: fail if any subject < 35 or average < 40
def pass_fail(row):
    if row['Average'] < 40:
        return 'Fail'
    if (row[subject_cols] < 35).any():
        return 'Fail'
    return 'Pass'

df['Result'] = df.apply(pass_fail, axis=1)

st.subheader('Processed Results')
st.dataframe(df.sort_values(by='Average', ascending=False).reset_index(drop=True))

# Summary metrics
st.subheader('Summary')
col1, col2, col3, col4 = st.columns(4)
col1.metric('Students', df.shape[0])
col2.metric('Class Average', f"{df['Average'].mean():.2f}")
col3.metric('Highest Average', f"{df['Average'].max():.2f}")
col4.metric('Lowest Average', f"{df['Average'].min():.2f}")

# Subject-wise statistics
st.subheader('Subject-wise Statistics')
subject_stats = df[subject_cols].agg(['mean','min','max','std']).T.rename(columns={'mean':'Mean','min':'Min','max':'Max','std':'Std'})
st.dataframe(subject_stats.style.format({'Mean':'{:.2f}','Min':'{:.2f}','Max':'{:.2f}','Std':'{:.2f}'}))

# Bar chart of subject averages
subj_avg = df[subject_cols].mean().reset_index()
subj_avg.columns = ['Subject','Average']
bar = alt.Chart(subj_avg).mark_bar().encode(x='Subject', y='Average', tooltip=['Subject','Average'])
st.altair_chart(bar, use_container_width=True)

# Top performers
st.subheader('Top Performers')
top_k = st.slider('Show top N students by Average', min_value=1, max_value=max(1, df.shape[0]), value=min(5, df.shape[0]))
top_students = df.sort_values(by='Average', ascending=False).head(top_k)[['StudentID','Name'] + subject_cols + ['Total','Average','Grade','Result']]
st.dataframe(top_students)

# Failing or at-risk students
st.subheader('Failing / At-risk Students')
fail_df = df[df['Result']=='Fail'][['StudentID','Name'] + subject_cols + ['Total','Average','Grade']]
if fail_df.empty:
    st.success('No failing students detected based on current rules.')
else:
    st.dataframe(fail_df)

# Distribution of averages
st.subheader('Distribution of Averages')
hist = alt.Chart(df).mark_bar().encode(
    alt.X('Average:Q', bin=alt.Bin(maxbins=20)),
    y='count()',
    tooltip=['count()']
)
st.altair_chart(hist, use_container_width=True)

# Download processed CSV
csv = df.to_csv(index=False).encode('utf-8')
st.download_button('Download processed CSV', data=csv, file_name='processed_students.csv', mime='text/csv')

# Notes and instructions
st.markdown('''
Notes:
- Expected input: a CSV where each row is a student and numeric columns represent subject scores.
- Basic info columns such as Name, StudentID, Age, Class are detected and excluded from subject calculations.
- Pass/Fail rule is configurable in the code (currently fails if any subject < 35 or average < 40).
''')
