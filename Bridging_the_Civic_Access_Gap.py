import streamlit as st
import pandas as pd
from datetime import datetime
from io import BytesIO
from pathlib import Path

try:
    import plotly.express as px
except ModuleNotFoundError as error:
    if error.name != "plotly":
        raise
    px = None

# Page Configuration
st.set_page_config(page_title="Civic Access Survey App", page_icon="📊", layout="wide")

# Custom Styling
st.markdown("""
    <style>
    .main-title {font-size: 2.2rem; font-weight: 800; color: #1E3A8A; margin-bottom: 0;}
    .sub-title {font-size: 1.05rem; color: #4B5563; margin-bottom: 1.5rem;}
    .stButton>button {background-color: #1E3A8A; color: white; font-weight: bold; border-radius: 8px; padding: 0.5rem 1.5rem;}
    </style>
""", unsafe_allow_html=True)

st.markdown('<p class="main-title">📊 Bridging the Civic Access Gap — Live Field Survey</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-title">Iqra University | Civics & Community Engagement Fieldwork App (Target: 35–50 Real Interviews)</p>', unsafe_allow_html=True)

DATA_FILE = Path(__file__).resolve().parent / "civic_survey_responses.csv"

QUESTIONS = [
    "1. Do you hold a valid, non-expired CNIC?",
    "2. Do you know the required documents & official fee for a NADRA B-Form?",
    "3. Is your name registered on the local voter list?",
    "4. Do you know how to check your voter registration via 8300 SMS?",
    "5. Do you know where your local Union Council (UC) office is located?",
    "6. Do you know how to submit an official municipal complaint (1339 / Portal)?",
    "7. Have you ever paid extra fees to an agent/middleman for civic documents?"
]

# Load existing responses if file exists
def load_data():
    if DATA_FILE.exists():
        return pd.read_csv(DATA_FILE)
    cols = ["Timestamp", "Interviewer", "Respondent_Name", "Occupation"] + QUESTIONS
    return pd.DataFrame(columns=cols)

df = load_data()

# Sidebar Progress Tracker
st.sidebar.header("🎯 Fieldwork Progress")
count = len(df)
st.sidebar.metric("Completed Interviews", f"{count} / 50", delta=f"{max(0, 35 - count)} left for min 35")
st.sidebar.progress(min(count / 50, 1.0))

csv_bytes = df.to_csv(index=False).encode("utf-8")
st.sidebar.download_button(
    label="⬇️ Download CSV",
    data=csv_bytes,
    file_name="civic_survey_responses.csv",
    mime="text/csv"
)

excel_buffer = BytesIO()
with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
    df.to_excel(writer, index=False, sheet_name="Survey Responses")
st.sidebar.download_button(
    label="⬇️ Download Excel",
    data=excel_buffer.getvalue(),
    file_name="civic_survey_responses.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)

# Two Main Tabs: Interview Form & Live Colorful Analytics
tab1, tab2 = st.tabs(["📝 New Interview Form", "📈 Live Charts & Summary Figures"])

with tab1:
    with st.form("survey_form", clear_on_submit=True):
        st.subheader("Step 1: Respondent Profile (Privacy Protected — No CNIC Needed)")
        col1, col2, col3 = st.columns(3)
        with col1:
            interviewer = st.selectbox("Group Member (Interviewer)", [
                "Abdul Wasay", "Mohib Abbasi", "Abdur Rafay", "Humna Fatima", "Abdul Ahad"
            ])
        with col2:
            resp_name = st.text_input("Respondent First Name / Nickname", placeholder="e.g., Ali (Optional)")
        with col3:
            occupation = st.selectbox("Occupation / Role", [
                "Campus Support Staff / Guard",
                "Student",
                "Shopkeeper / Vendor",
                "Canteen / Food Worker",
                "Driver / Delivery Rider",
                "Other"
            ])

        st.divider()
        st.subheader("Step 2: 7 Key Civic Awareness Questions (Yes / No)")

        answers = {}
        for q in QUESTIONS:
            answers[q] = st.radio(q, ["Yes", "No"], horizontal=True, index=1)

        submitted = st.form_submit_button("✅ Save Interview Response")

        if submitted:
            new_row = {
                "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "Interviewer": interviewer,
                "Respondent_Name": resp_name.strip() if resp_name.strip() else f"Respondent #{count + 1}",
                "Occupation": occupation,
                **answers
            }
            pd.DataFrame([new_row]).to_csv(
                DATA_FILE,
                mode="a",
                header=not DATA_FILE.exists(),
                index=False
            )
            df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
            st.success(f"Saved! Total real responses collected: {len(df)}")
            st.rerun()

with tab2:
    if len(df) == 0:
        st.info("No interviews recorded yet. Fill out the first interview in the 'New Interview Form' tab to see live colorful charts!")
    else:
        st.subheader(f"Live Statistical Figures (N = {len(df)} Real Respondents)")

        # Top KPI Metrics
        m1, m2, m3, m4 = st.columns(4)
        valid_cnic_pct = (df[QUESTIONS[0]] == "Yes").mean() * 100
        sms_8300_pct = (df[QUESTIONS[3]] == "Yes").mean() * 100
        complaint_pct = (df[QUESTIONS[5]] == "Yes").mean() * 100
        agent_pct = (df[QUESTIONS[6]] == "Yes").mean() * 100

        m1.metric("Valid CNIC Holders", f"{valid_cnic_pct:.1f}%", f"{(df[QUESTIONS[0]] == 'Yes').sum()} / {len(df)}")
        m2.metric("Know 8300 SMS Check", f"{sms_8300_pct:.1f}%", f"{(df[QUESTIONS[3]] == 'Yes').sum()} / {len(df)}")
        m3.metric("Know Complaint Filing", f"{complaint_pct:.1f}%", f"{(df[QUESTIONS[5]] == 'Yes').sum()} / {len(df)}")
        m4.metric("Paid Extra to Agent", f"{agent_pct:.1f}%", f"{(df[QUESTIONS[6]] == 'Yes').sum()} / {len(df)}")

        st.divider()

        # Prepare Summary Table for Charts
        short_labels = [
            "1. Valid CNIC",
            "2. B-Form Rules",
            "3. Registered Voter",
            "4. 8300 SMS Check",
            "5. Knows Local UC",
            "6. Complaint Filing",
            "7. Paid Agent Extra"
        ]
        summary_rows = []
        for short_q, full_q in zip(short_labels, QUESTIONS):
            yes_c = (df[full_q] == "Yes").sum()
            no_c = (df[full_q] == "No").sum()
            summary_rows.append({
                "Indicator": short_q,
                "Yes": yes_c,
                "No": no_c,
                "Yes %": round(yes_c / len(df) * 100, 1),
                "No %": round(no_c / len(df) * 100, 1)
            })
        summary_df = pd.DataFrame(summary_rows)

        c1, c2 = st.columns([3, 2])
        if px is None:
            st.warning("Plotly is not installed. Showing basic charts until Plotly is available.")

        with c1:
            # Colorful Grouped Bar Chart
            melted = summary_df.melt(id_vars="Indicator", value_vars=["Yes", "No"], var_name="Response", value_name="Count")
            if px is None:
                st.subheader("Civic Service Awareness Breakdown (Yes vs. No)")
                st.bar_chart(melted, x="Indicator", y="Count", color="Response")
            else:
                fig_bar = px.bar(
                    melted,
                    x="Indicator",
                    y="Count",
                    color="Response",
                    barmode="group",
                    text="Count",
                    title="Civic Service Awareness Breakdown (Yes vs. No)",
                    color_discrete_map={"Yes": "#10B981", "No": "#EF4444"}
                )
                fig_bar.update_traces(textposition="outside")
                fig_bar.update_layout(xaxis_tickangle=-20, plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig_bar, use_container_width=True)

        with c2:
            # Colorful Donut / Pie Chart of Respondent Occupations
            occ_counts = df["Occupation"].value_counts().reset_index()
            occ_counts.columns = ["Occupation", "Count"]
            if px is None:
                st.subheader("Respondents by Occupation")
                st.bar_chart(occ_counts, x="Occupation", y="Count")
            else:
                fig_pie = px.pie(
                    occ_counts,
                    names="Occupation",
                    values="Count",
                    hole=0.4,
                    title="Respondents by Occupation",
                    color_discrete_sequence=px.colors.qualitative.Bold
                )
                fig_pie.update_traces(textinfo="percent+label")
                st.plotly_chart(fig_pie, use_container_width=True)

        st.subheader("📋 Copy-Paste Table for Your Word Report")
        st.dataframe(summary_df, use_container_width=True)

        with st.expander("View Raw Interview Log & Team Contributions"):
            st.bar_chart(df["Interviewer"].value_counts())
            st.dataframe(df, use_container_width=True)