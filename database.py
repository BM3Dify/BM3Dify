def get_rows(client, table):
    response = client.table(table).select("*").order("created_at", desc=True).execute()
    return response.data or []

def insert_row(client, table, values):
    return client.table(table).insert(values).execute()

def update_row(client, table, row_id, values):
    return client.table(table).update(values).eq("id", row_id).execute()

def delete_row(client, table, row_id):
    return client.table(table).delete().eq("id", row_id).execute()
