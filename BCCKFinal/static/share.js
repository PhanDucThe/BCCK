document.addEventListener("DOMContentLoaded", function () {

    // Lặp qua mọi share-wrapper
    document.querySelectorAll(".share-wrapper").forEach(wrapper => {

        const shareBtn = wrapper.querySelector(".btn-share");
        const shareMenu = wrapper.querySelector(".share-menu");

        if (!shareBtn || !shareMenu) return;

        // Lấy đúng URL chi tiết bài viết từ data-url
        const url = window.location.origin + shareBtn.dataset.url;

        // Toggle menu
        shareBtn.addEventListener("click", function (e) {
            e.stopPropagation();

            // Đóng tất cả menu khác
            document.querySelectorAll(".share-menu").forEach(m => {
                if (m !== shareMenu) m.classList.add("d-none");
            });

            shareMenu.classList.toggle("d-none");
        });

        // Facebook
        const fb = wrapper.querySelector(".share-facebook");
        if (fb) fb.addEventListener("click", () => {
            window.open(`https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(url)}`);
        });

        // Zalo
        const zalo = wrapper.querySelector(".share-zalo");
        if (zalo) zalo.addEventListener("click", () => {
            window.open(`https://zalo.me/share?url=${encodeURIComponent(url)}`);
        });

        // Copy link
        const copy = wrapper.querySelector(".share-copy");
        if (copy) copy.addEventListener("click", () => {
            navigator.clipboard.writeText(url);
            alert("Đã sao chép liên kết bài viết!");
        });

    });

    // Click ra ngoài → đóng toàn bộ
    document.addEventListener("click", () => {
        document.querySelectorAll(".share-menu").forEach(m => m.classList.add("d-none"));
    });
});
