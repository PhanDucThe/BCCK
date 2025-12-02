function showToast(message) {
    let toast = document.createElement("div");
    toast.className = "custom-toast";
    toast.innerText = message;
    document.body.appendChild(toast);

    setTimeout(() => {
        toast.classList.add("show");
    }, 10);

    setTimeout(() => {
        toast.classList.remove("show");
        setTimeout(() => toast.remove(), 300);
    }, 1500);
}

// LẤY CSRF
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== "") {
        const cookies = document.cookie.split(";");
        for (let cookie of cookies) {
            cookie = cookie.trim();
            if (cookie.startsWith(name + "=")) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

const csrftoken = getCookie("csrftoken");

// 1️⃣ XỬ LÝ ICON BOOKMARK DƯỚI BÀI
document.querySelectorAll(".btn-save").forEach(btn => {
    btn.addEventListener("click", () => toggleSave(btn.dataset.id));
});

// 2️⃣ XỬ LÝ SAVE/UNSAVE TRONG DROPDOWN
document.querySelectorAll(".btn-dropdown-save").forEach(item => {
    item.addEventListener("click", () => toggleSave(item.dataset.id));
});

// 3️⃣ HÀM CHUNG
function toggleSave(postId) {
    fetch(`/save-post/${postId}/`, {
        method: "POST",
        headers: { "X-CSRFToken": csrftoken }
    })
    .then(res => res.json())
    .then(data => {

        // ĐỔI TRẠNG THÁI ICON BOOKMARK (ở dưới bài)
        const btnIcon = document.querySelector(`.btn-save[data-id="${postId}"]`);
        if (btnIcon) {
            if (data.saved) btnIcon.classList.add("active");
            else btnIcon.classList.remove("active");
        }

        // ĐỔI TEXT TRONG DROPDOWN (SỬA innerHTML CHO ĐÚNG)
        const dropItem = document.querySelector(`.btn-dropdown-save[data-id="${postId}"]`);
        if (dropItem) {
            dropItem.innerHTML = data.saved ? "Bỏ lưu bài viết" : "Lưu bài viết";
        }

        // THÔNG BÁO KIỂU REDDIT
        showToast(data.saved ? "Đã lưu bài viết!" : "Đã bỏ lưu bài viết!");
    });
}
