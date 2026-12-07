"""Streamlit UI for the job application tracker. Run with: streamlit run app.py"""

import streamlit as st
from datetime import date
from projects.final_project.store import ApplicationStore

st.set_page_config(
    page_title="Job Application Tracker & Link Shortener",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Streamlit reruns this script on every interaction; cache_resource keeps one store.
@st.cache_resource
def get_store():
    return ApplicationStore("job_tracker.db")

store = get_store()


def flash(message: str) -> None:
    """Keep a success message for the next run, since st.rerun() wipes anything shown before it."""
    st.session_state["flash"] = message


def render_application_form(store_instance: ApplicationStore, app_data: dict = None, key_prefix: str = "app_form") -> bool:
    """Show the add form, or the edit form when app_data is given. Returns True after a successful save."""
    is_edit = app_data is not None
    form_title = f"Edit Application #{app_data['id']}" if is_edit else "Add New Job Application"
    button_label = "Save Changes" if is_edit else "Submit Application"

    with st.form(f"{key_prefix}_form", clear_on_submit=not is_edit):
        st.subheader(form_title)
        c1, c2 = st.columns(2)

        with c1:
            company = st.text_input(
                "Company Name *",
                value=app_data['company'] if is_edit else "",
                placeholder="e.g. Acme Corp"
            )
            role = st.text_input(
                "Job Role / Title *",
                value=app_data['role'] if is_edit else "",
                placeholder="e.g. Junior Data Analyst"
            )

        with c2:
            status_options = ["Applied", "Interviewing", "Offer", "Rejected"]
            current_status = app_data['status'] if is_edit else "Applied"
            idx = status_options.index(current_status) if current_status in status_options else 0
            status = st.selectbox("Application Status", status_options, index=idx)

            default_date = date.fromisoformat(app_data['date_applied']) if (is_edit and app_data.get('date_applied')) else date.today()
            date_applied = st.date_input("Date Applied", value=default_date)

        posting_url = st.text_input(
            "Posting URL (http:// or https://) *",
            value=app_data['posting_url'] if is_edit else "",
            placeholder="https://company.com/careers/job-123"
        )

        submitted = st.form_submit_button(button_label, use_container_width=True)

        if submitted:
            clean_company = company.strip()
            clean_role = role.strip()
            clean_url = posting_url.strip()

            if not clean_company or not clean_role:
                st.error("Company Name and Job Role are required.")
                return False

            if not clean_url or not clean_url.startswith(("http://", "https://")):
                st.error("Posting URL must start with http:// or https://")
                return False

            if is_edit:
                success = store_instance.update_application(
                    app_id=app_data['id'],
                    company=clean_company,
                    role=clean_role,
                    status=status,
                    date_applied=str(date_applied),
                    posting_url=clean_url
                )
                if success:
                    flash("Application updated.")
                    return True
                else:
                    st.error("Update failed: application not found.")
                    return False
            else:
                new_id = store_instance.add_application(
                    company=clean_company,
                    role=clean_role,
                    status=status,
                    date_applied=str(date_applied),
                    posting_url=clean_url
                )
                if new_id:
                    code = store_instance.id_to_code(new_id)
                    flash(f"Application added. Short code: **`{code}`**")
                    return True
                else:
                    st.error("Could not add the application.")
                    return False

    return False


# ?code=<short code> or ?id=<id> in the URL shows the lookup page instead of the dashboard.
query_params = st.query_params
target_code = query_params.get("code") or query_params.get("id")

if target_code:
    st.title("Short Link Lookup")
    target_app = store.get_application_by_short_code(str(target_code))

    # Fallback if target_code was passed as raw integer ID
    if not target_app and str(target_code).isdigit():
        target_app = store.get_application_by_id(int(target_code))

    if target_app:
        st.success(f"Found application: **{target_app['company']}**, *{target_app['role']}*")
        st.info(f"Status: **{target_app['status']}** | Applied: {target_app['date_applied']}")
        st.markdown(f"**Short Code:** `{target_app['short_code']}`")
        st.markdown(f"**Destination URL:** `{target_app['posting_url']}`")

        c1, c2 = st.columns(2)
        with c1:
            st.link_button("Open Job Posting", target_app['posting_url'], use_container_width=True)
        with c2:
            if st.button("Back to Dashboard", use_container_width=True):
                st.query_params.clear()
                st.rerun()
    else:
        st.error(f"No application found for **`{target_code}`**.")
        if st.button("Back to Dashboard"):
            st.query_params.clear()
            st.rerun()

    st.stop()


st.title("Job Application Tracker & Link Shortener")
st.caption("Track job applications and their follow-ups. Each application gets a base-36 short code.")

if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))

st.sidebar.header("Summary")
stats = store.get_summary_stats()
st.sidebar.metric("Total Applications", stats["Total"])

m1, m2 = st.sidebar.columns(2)
m1.metric("Applied", stats["Applied"])
m2.metric("Interviewing", stats["Interviewing"])

m3, m4 = st.sidebar.columns(2)
m3.metric("Offers", stats["Offer"])
m4.metric("Rejected", stats["Rejected"])

st.sidebar.divider()
st.sidebar.header("Filter & Search")
status_filter = st.sidebar.selectbox("Filter by Status", ["All", "Applied", "Interviewing", "Offer", "Rejected"])
search_query = st.sidebar.text_input("Search Company / Role", placeholder="Type company or role...")

st.sidebar.divider()
st.sidebar.markdown("""
**Short Link Lookup**
Enter a short code such as `1` or `a`.
""")
test_code_input = st.sidebar.text_input("Short Code", placeholder="e.g. 1 or a", key="sidebar_code_input")
if st.sidebar.button("Look Up"):
    if test_code_input.strip():
        st.query_params["code"] = test_code_input.strip()
        st.rerun()

tab_list, tab_add = st.tabs(["Applications", "Add Application"])

with tab_add:
    if render_application_form(store, key_prefix="main_add"):
        st.rerun()

with tab_list:
    apps = store.get_applications(status_filter=status_filter, search_query=search_query)

    if not apps:
        st.info("No applications match the current filter and search.")
    else:
        st.subheader(f"Showing {len(apps)} Application(s)")

        for app in apps:
            short_code = app["short_code"]
            status_colors = {
                "Applied": "🟦",
                "Interviewing": "🟧",
                "Offer": "🟩",
                "Rejected": "🟥"
            }
            icon = status_colors.get(app["status"], "⚪")

            with st.expander(f"{icon} **{app['company']}**, {app['role']} (Status: {app['status']}) | Code: `{short_code}`"):
                col_info, col_actions = st.columns([3, 1])

                with col_info:
                    st.markdown(f"**Company:** {app['company']}")
                    st.markdown(f"**Role:** {app['role']}")
                    st.markdown(f"**Date Applied:** {app['date_applied']}")
                    st.markdown(f"**Short Code:** `{short_code}`")
                    st.markdown(f"**Posting URL:** [{app['posting_url']}]({app['posting_url']})")
                    st.link_button(f"Open Posting ({short_code})", app['posting_url'])

                with col_actions:
                    st.markdown("**Actions**")
                    if st.button("Edit Application", key=f"btn_edit_{app['id']}", use_container_width=True):
                        st.session_state[f"editing_{app['id']}"] = not st.session_state.get(f"editing_{app['id']}", False)

                    if st.button("Delete Application", key=f"btn_del_{app['id']}", use_container_width=True):
                        if store.delete_application(app['id']):
                            flash(f"Deleted {app['company']} application.")
                            st.rerun()

                if st.session_state.get(f"editing_{app['id']}", False):
                    st.divider()
                    if render_application_form(store, app_data=app, key_prefix=f"edit_{app['id']}"):
                        st.session_state[f"editing_{app['id']}"] = False
                        st.rerun()

                st.divider()

                st.markdown("#### Follow-ups")
                follow_ups = store.get_follow_ups(app['id'])

                if follow_ups:
                    for fu in follow_ups:
                        c_fu_text, c_fu_act = st.columns([4, 1])
                        with c_fu_text:
                            st.markdown(f"• **{fu['date']}**: {fu['notes']}")
                        with c_fu_act:
                            if st.button("Delete", key=f"del_fu_{fu['id']}"):
                                store.delete_follow_up(fu['id'])
                                st.rerun()
                else:
                    st.caption("No follow-ups recorded yet.")

                with st.form(key=f"add_fu_form_{app['id']}"):
                    st.markdown("**Add Follow-up**")
                    fc1, fc2 = st.columns([1, 3])
                    with fc1:
                        fu_date = st.date_input("Date", value=date.today(), key=f"fu_date_in_{app['id']}")
                    with fc2:
                        fu_notes = st.text_input("Follow-up Details", placeholder="e.g. Sent thank you note to interviewer", key=f"fu_notes_in_{app['id']}")

                    if st.form_submit_button("Add Follow-up"):
                        if fu_notes.strip():
                            store.add_follow_up(app['id'], str(fu_date), fu_notes.strip())
                            flash("Follow-up added.")
                            st.rerun()
                        else:
                            st.error("Please enter follow-up details.")
