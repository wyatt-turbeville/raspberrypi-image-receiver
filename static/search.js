const btn = document.getElementById("download-csv-btn");

function escapeCsvCell(value) {
    const str = value == null ? "" : String(value).trim();
    const escaped = str.replace(/"/g, '""');
    return /[",\r\n]/.test(escaped) ? `"${escaped}"` : escaped;
}

function tableToCsv(tableSelector) {
    const table = document.querySelector(tableSelector);
    if (!table) {
        return "";
    }

    const rows = Array.from(table.querySelectorAll("tr"));
    return rows
        .map((tr) => {
            const cells = Array.from(tr.querySelectorAll("th, td"));
            return cells.map((cell) => escapeCsvCell(cell.textContent)).join(",");
        })
        .join("\r\n");
}

btn?.addEventListener("click", () => {
    const csvContent = tableToCsv(".results_container table");
    if (!csvContent) {
        return;
    }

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