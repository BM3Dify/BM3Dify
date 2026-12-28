import streamlit as st
from supabase import create_client
from calculator import calculate_cost
from database import get_rows, insert_row, update_row, delete_row

st.set_page_config(page_title="BM3Dify | Business Manager", page_icon="🖨️", layout="wide")

st.markdown("""
<style>
.stApp { background: #F5F0E6; }
[data-testid="stSidebar"] { background: #E9DFD0; }
h1,h2,h3,p,label { color: #493629; }
div.stButton > button { background:#634832; color:white; border-radius:8px; }
div[data-testid="stMetric"] { background:#EEE5D8; padding:14px; border-radius:10px; }
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def supabase_client():
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_ANON_KEY"])

def logout():
    st.session_state.pop("user", None)
    st.session_state.pop("access_token", None)
    st.session_state.pop("refresh_token", None)
    st.rerun()

if "user" not in st.session_state:
    st.title("BM3Dify")
    st.caption("We 3D-ify your imagination.")
    st.subheader("Partner login")
    with st.form("login_form"):
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", use_container_width=True)
    if submitted:
        try:
            result = supabase_client().auth.sign_in_with_password({"email": email, "password": password})
            st.session_state.user = result.user
            st.session_state.access_token = result.session.access_token
            st.session_state.refresh_token = result.session.refresh_token
            st.rerun()
        except Exception:
            st.error("Login failed. Check your email and password, or ask the BM3Dify admin to invite you.")
    st.info("Access is invitation-only. Ask the BM3Dify administrator to create your account.")
    st.stop()

# Apply the signed-in user's JWT to PostgREST so database RLS uses their identity.
client = supabase_client()
client.postgrest.auth(st.session_state.access_token)
user = st.session_state.user

try:
    profile = client.table("profiles").select("full_name,role").eq("id", user.id).single().execute().data
    role = profile.get("role", "partner") if profile else "partner"
except Exception:
    role = "partner"

with st.sidebar:
    st.title("BM3Dify")
    st.caption("Business Manager")
    st.write(f"Signed in: **{user.email}**")
    st.write(f"Role: **{role.title()}**")
    page = st.radio("Navigation", [
        "Dashboard", "Cost Calculator", "Products", "Filament Inventory",
        "Orders", "Expenses"
    ])
    st.button("Sign out", on_click=logout, use_container_width=True)

def money(x):
    return f"₹{float(x or 0):,.2f}"

if page == "Dashboard":
    st.title("Business Dashboard")
    st.caption("Your shared BM3Dify workspace")
    products = get_rows(client, "products")
    orders = get_rows(client, "orders")
    filament = get_rows(client, "filament")
    expenses = get_rows(client, "expenses")
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Products", len(products))
    c2.metric("Orders", len(orders))
    c3.metric("Filament types", len(filament))
    c4.metric("Recorded expenses", money(sum(float(x.get("amount") or 0) for x in expenses)))
    st.subheader("Recent orders")
    st.dataframe(orders[:10], use_container_width=True, hide_index=True)

elif page == "Cost Calculator":
    st.title("3D Printing Cost Calculator")
    a,b,c = st.columns(3)
    with a:
        name = st.text_input("Product name", "New 3D Print")
        grams = st.number_input("Filament used (g)", min_value=0.0, value=35.0)
        filament_price = st.number_input("Filament price (₹/kg)", min_value=0.0, value=1000.0)
    with b:
        hours = st.number_input("Print time (hours)", min_value=0.0, value=1.17)
        watts = st.number_input("Average printer power (W)", min_value=0.0, value=150.0)
        electricity = st.number_input("Electricity rate (₹/kWh)", min_value=0.0, value=6.0)
    with c:
        printer_price = st.number_input("Printer purchase price (₹)", min_value=0.0, value=47000.0)
        lifetime = st.number_input("Expected printer life (hours)", min_value=1.0, value=5000.0)
        wastage = st.number_input("Material wastage (%)", min_value=0.0, value=2.0)
    d,e,f = st.columns(3)
    with d:
        labour = st.number_input("Labour per item (₹)", min_value=0.0, value=0.0)
        packaging = st.number_input("Packaging per item (₹)", min_value=0.0, value=0.0)
    with e:
        other = st.number_input("Other cost per item (₹)", min_value=0.0, value=0.0)
        payment_fee = st.number_input("Payment/platform fee (%)", min_value=0.0, max_value=99.0, value=0.0)
    with f:
        margin = st.number_input("Target profit margin (%)", min_value=0.0, max_value=99.0, value=40.0)
        qty = st.number_input("Order quantity", min_value=1, value=1)
    result = calculate_cost(grams, filament_price, wastage, hours, watts, electricity,
                            printer_price, lifetime, labour, packaging, other,
                            payment_fee, margin)
    x,y,z = st.columns(3)
    x.metric("Production cost / item", money(result["production_cost"]))
    y.metric("Suggested selling price / item (before GST)", money(result["selling_price"]))
    z.metric("Profit / item", money(result["profit"]))
    st.metric("Estimated total profit", money(result["profit"] * qty))
    st.dataframe([{"Cost component": k, "Amount": money(v)} for k,v in result["breakdown"].items()],
                 use_container_width=True, hide_index=True)
    st.caption("Power draw is an estimate. Replace it with measured average consumption for more accurate costing.")

elif page == "Products":
    st.title("Product Management")
    with st.form("add_product"):
        pname = st.text_input("Product name")
        desc = st.text_area("Description")
        grams = st.number_input("Filament grams", min_value=0.0, value=0.0)
        hours = st.number_input("Print hours", min_value=0.0, value=0.0)
        margin = st.number_input("Target margin (%)", min_value=0.0, max_value=99.0, value=40.0)
        save = st.form_submit_button("Save product")
    if save and pname.strip():
        try:
            insert_row(client, "products", {"product_name":pname.strip(),"description":desc,
                       "filament_grams":grams,"print_hours":hours,"target_margin":margin})
            st.success("Product saved.")
        except Exception as ex: st.error(f"Could not save product: {ex}")
    st.dataframe(get_rows(client,"products"), use_container_width=True, hide_index=True)

elif page == "Filament Inventory":
    st.title("Filament Inventory")
    with st.form("add_filament"):
        brand = st.text_input("Brand")
        material = st.selectbox("Material", ["PLA","PETG","ABS","ASA","TPU","Other"])
        color = st.text_input("Color")
        weight = st.number_input("Spool weight (g)", min_value=1.0, value=1000.0)
        price = st.number_input("Purchase price (₹)", min_value=0.0, value=1000.0)
        remaining = st.number_input("Remaining stock (g)", min_value=0.0, value=1000.0)
        save = st.form_submit_button("Add filament")
    if save:
        try:
            insert_row(client,"filament",{"brand":brand,"material":material,"color":color,
                       "spool_weight_grams":weight,"purchase_price":price,"remaining_grams":remaining})
            st.success("Filament added.")
        except Exception as ex: st.error(f"Could not save filament: {ex}")
    st.dataframe(get_rows(client,"filament"), use_container_width=True, hide_index=True)

elif page == "Orders":
    st.title("Order Management")
    products = get_rows(client,"products")
    product_options = {p["product_name"]:p["id"] for p in products}
    with st.form("add_order"):
        customer = st.text_input("Customer name")
        product_name = st.selectbox("Product", list(product_options)) if product_options else None
        qty = st.number_input("Quantity", min_value=1, value=1)
        price = st.number_input("Selling price per item (₹)", min_value=0.0, value=0.0)
        status = st.selectbox("Status", ["pending","in production","completed","dispatched","cancelled"])
        notes = st.text_area("Notes")
        save = st.form_submit_button("Create order", disabled=not bool(products))
    if save:
        try:
            insert_row(client,"orders",{"customer_name":customer,"product_id":product_options[product_name],
                       "quantity":qty,"selling_price":price,"order_status":status,"notes":notes})
            st.success("Order created.")
        except Exception as ex: st.error(f"Could not create order: {ex}")
    st.dataframe(get_rows(client,"orders"), use_container_width=True, hide_index=True)

elif page == "Expenses":
    st.title("Business Expenses")
    with st.form("add_expense"):
        expense_name = st.text_input("Expense name")
        category = st.selectbox("Category",["Filament","Packaging","Maintenance","Shipping","Marketing","Other"])
        amount = st.number_input("Amount (₹)", min_value=0.0, value=0.0)
        notes = st.text_area("Notes")
        save = st.form_submit_button("Record expense")
    if save and expense_name.strip():
        try:
            insert_row(client,"expenses",{"expense_name":expense_name.strip(),"category":category,
                       "amount":amount,"notes":notes})
            st.success("Expense recorded.")
        except Exception as ex: st.error(f"Could not record expense: {ex}")
    st.dataframe(get_rows(client,"expenses"), use_container_width=True, hide_index=True)
