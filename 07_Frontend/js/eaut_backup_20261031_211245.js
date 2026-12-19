document.addEventListener(
    "DOMContentLoaded",
    () => {
        const select = document.getElementById(
            "majorSelect"
        );

        const button = document.getElementById(
            "continueButton"
        );

        const status = document.getElementById(
            "statusMessage"
        );

        button.addEventListener("click", () => {
            if (!select.value) {
                status.textContent =
                    "Vui long chon nganh hoc.";
                return;
            }

            if (select.value === "THERMAL") {
                status.textContent =
                    "Da chon nganh Nhiet. " +
                    "Bieu mau danh gia se duoc " +
                    "tich hop o buoc tiep theo.";
            }
        });
    }
);
