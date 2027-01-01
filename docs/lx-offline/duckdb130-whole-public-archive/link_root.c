/* Public stock DuckDB C API link root; this workflow does not execute it. */
#include <duckdb.h>
#include <stdint.h>
int main(void) {
    duckdb_database db = 0;
    duckdb_connection con = 0;
    duckdb_result result = {0};
    if (duckdb_open(0, &db) != DuckDBSuccess) return 1;
    if (duckdb_connect(db, &con) != DuckDBSuccess) {
        duckdb_close(&db);
        return 2;
    }
    duckdb_state state = duckdb_query(con, "SELECT 42::BIGINT", &result);
    int rc = (state == DuckDBSuccess && duckdb_value_int64(&result, 0, 0) == 42) ? 0 : 3;
    duckdb_destroy_result(&result);
    duckdb_disconnect(&con);
    duckdb_close(&db);
    return rc;
}
