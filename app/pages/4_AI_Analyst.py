import sys
from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.express as px


PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from ai_analyst.engine import ask_question
from ai_analyst.answer_formatter import format_value


st.set_page_config(
    page_title="AI Analyst | Tomato Ads",
    page_icon="🤖",
    layout="wide"
)


st.title("🤖 Tomato Ads AI Analyst")

st.markdown(
    """
    Ask business questions about Boost advertising,
    restaurant performance, customer conversion,
    GMV and platform trends.

    The AI Analyst translates your question into SQL,
    validates it and calculates answers directly
    from the analytics database.
    """
)


# --------------------------------------------------
# Suggested questions
# --------------------------------------------------

st.subheader("Suggested questions")

suggested_questions = [
    "What was total GMV over the six months?",
    "What is the overall ROAS of Boost?",
    "Which city has the highest CTR?",
    "Show weekly GMV trends across all cities.",
    "Which cuisine converts clicks to orders best?",
    "What was the attributed ROAS in Pune during week 12?"
]


if "analyst_question" not in st.session_state:
    st.session_state.analyst_question = ""

if "analyst_result" not in st.session_state:
    st.session_state.analyst_result = None


def select_question(question):

    st.session_state.analyst_question = question


cols = st.columns(2)

for i, question in enumerate(suggested_questions):

    with cols[i % 2]:

        st.button(
            question,
            key=f"suggestion_{i}",
            use_container_width=True,
            on_click=select_question,
            args=(question,)
        )


# --------------------------------------------------
# Question input
# --------------------------------------------------

st.divider()

with st.form("analyst_form"):

    question = st.text_area(
        "Ask your business question",
        key="analyst_question",
        height=100,
        placeholder=(
            "Example: Which city generated "
            "the highest GMV?"
        )
    )

    submitted = st.form_submit_button(
        "Analyze question",
        type="primary",
        use_container_width=True
    )


if submitted:

    if not question.strip():

        st.warning("Please enter a question.")

    else:

        with st.spinner(
            "Interpreting your question and analyzing data..."
        ):

            st.session_state.analyst_result = (
                ask_question(question)
            )

            st.session_state.answered_question = question


# --------------------------------------------------
# Display results
# --------------------------------------------------

result = st.session_state.analyst_result


if result is not None:

    st.divider()

    st.subheader("Analysis result")

    st.caption(
        st.session_state.get("answered_question", "")
    )

    action = result.get("action", "")

    if action == "clarify":

        st.info(result["answer"])

    elif action == "refuse":

        st.warning(result["answer"])

    elif action == "unsupported":

        st.info(result["answer"])

    elif action == "error":

        st.error(result["answer"])

    elif action == "query":

        value = result.get("value")

        if value is not None:

            metric_label = (
                result.get("metric", "Result")
                .replace("_", " ")
                .upper()
            )

            st.metric(
                metric_label or "Result",
                format_value(
                    value,
                    result.get("unit", "")
                )
            )

        st.markdown(result["answer"])


        # ------------------------------------------
        # Result data
        # ------------------------------------------

        df = pd.DataFrame(
            result.get("data", [])
        )


        if not df.empty:

            chart_type = result.get(
                "chart_type", "none"
            )

            numeric_columns = (
                df.select_dtypes(include="number")
                .columns.tolist()
            )

            dimension_columns = [
                column
                for column in df.columns
                if column not in numeric_columns
            ]

            # Support numeric week dimensions
            for column in [
                "analysis_week",
                "week",
                "month",
                "year"
            ]:

                if column in numeric_columns:

                    numeric_columns.remove(column)

                    dimension_columns.insert(0, column)


            # --------------------------------------
            # Automatic visualization
            # --------------------------------------

            if (
                len(df) > 1
                and numeric_columns
                and dimension_columns
                and chart_type in {"bar", "line"}
            ):

                st.subheader("Visualization")

                x_column = dimension_columns[0]

                y_column = numeric_columns[0]

                if chart_type == "line":

                    chart_data = df.sort_values(x_column)

                    fig = px.line(
                        chart_data,
                        x=x_column,
                        y=y_column,
                        markers=True
                    )

                else:

                    fig = px.bar(
                        df,
                        x=x_column,
                        y=y_column
                    )

                fig.update_layout(
                    xaxis_title=(
                        x_column.replace("_", " ").title()
                    ),
                    yaxis_title=(
                        y_column.replace("_", " ").title()
                    ),
                    height=400
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )


            # --------------------------------------
            # Data table and download
            # --------------------------------------

            st.subheader("Result data")

            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                label="Download results as CSV",
                data=df.to_csv(index=False),
                file_name="ai_analyst_results.csv",
                mime="text/csv"
            )


        # ------------------------------------------
        # SQL transparency
        # ------------------------------------------

        with st.expander("View executed SQL"):

            st.code(
                result.get("sql", ""),
                language="sql"
            )


        # ------------------------------------------
        # Execution metadata
        # ------------------------------------------

        with st.expander("Execution details"):

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Rows returned",
                result.get("row_count", 0)
            )

            col2.metric(
                "SQL execution",
                f"{result.get('query_time_seconds', 0):.3f}s"
            )

            col3.metric(
                "Total response time",
                f"{result.get('total_time_seconds', 0):.2f}s"
            )

            usage = result.get("token_usage", {})

            if usage:

                st.json(usage)


# --------------------------------------------------
# Methodology and limitations
# --------------------------------------------------

st.divider()

with st.expander("How the AI Analyst works"):

    st.markdown(
        """
        1. Interprets the question using the semantic layer.
        2. Generates DuckDB-compatible SQL.
        3. Validates SQL against security rules.
        4. Executes the query using a read-only connection.
        5. Formats actual database results.
        6. Displays the answer, data and executed SQL.

        **Important limitations**

        - Attributed ROAS is not incremental ROAS.
        - Restaurant-level causal effects are not established.
        - Ambiguous questions may require clarification.
        - AI-generated SQL can contain analytical errors.
        - API rate limits may increase response time.
        """
    )