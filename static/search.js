const btn = document.getElementById("download-csv-btn");
const dataEl = document.getElementById("selected-rows-data");

function escapeCsvCell(value) {
    const str = value == null ? "" : String(value);
    const escaped = str.replace(/"/g, '""');
    return /[",\r\n]/.test(escaped) ? `"${escaped}"` : escaped;
}

function rowsToCsv(rows) {
    return rows
        .map((row) => row.map(escapeCsvCell).join(","))
        .join("\r\n");
}

btn?.addEventListener("click", () => {
    const selectedRows = dataEl ? JSON.parse(dataEl.textContent || "[]") : [];
    const csvContent = rowsToCsv(selectedRows);

    // UTF-8 BOM helps Excel open non-ASCII characters cleanly
    const blob = new Blob(["\uFEFF" + csvContent], {
        type: "text/csv;charset=utf-8;",
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "selected_rows.csv";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
});