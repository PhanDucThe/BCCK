// static/profile.js

// ====== KÍCH HOẠT TAB KHI TRANG TẢI (DỰA VÀO ?tab=...) ======
function activateInitialTab() {
  const urlParams = new URLSearchParams(window.location.search);
  const initialTab = urlParams.get("tab") || "overview";

  const allTabLinks = document.querySelectorAll(".reddit-tabs li");
  const allTabPanes = document.querySelectorAll(".tab-pane");
  if (!allTabLinks.length) return;

  allTabLinks.forEach((link) => link.classList.remove("active"));
  allTabPanes.forEach((pane) => pane.classList.remove("active"));

  const activeLink = document.querySelector(
    `.reddit-tabs li[data-tab="${initialTab}"]`
  );
  const activePane = document.getElementById(initialTab);

  if (activeLink) {
    activeLink.classList.add("active");
    if (activePane) activePane.classList.add("active");
  } else {
    // fallback overview nếu ?tab= linh tinh
    const ovLink = document.querySelector(
      '.reddit-tabs li[data-tab="overview"]'
    );
    const ovPane = document.getElementById("overview");
    ovLink && ovLink.classList.add("active");
    ovPane && ovPane.classList.add("active");
  }
}

// ====== MODAL XOÁ (BOOTSTRAP) ======
function showDeleteModal(modalId, event) {
  const modalElement = document.getElementById(modalId);

  if (event) event.stopPropagation();
  if (modalElement && typeof bootstrap !== "undefined") {
    const deleteModal = new bootstrap.Modal(modalElement);
    deleteModal.show();
  } else {
    console.error("Lỗi: Không tìm thấy Modal hoặc Bootstrap.");
  }
}
// Cho HTML dùng: onclick="showDeleteModal('modal-id', event)"
window.showDeleteModal = showDeleteModal;

// ====================================================
// =============== MAIN DOMCONTENTLOADED ==============
// ====================================================
document.addEventListener("DOMContentLoaded", function () {
  // Kích hoạt tab ban đầu theo ?tab=
  activateInitialTab();

  // ====== TABS: click -> đổi ?tab= rồi reload ======
  const tabs = document.querySelectorAll(".reddit-tabs li");
  if (tabs.length) {
    tabs.forEach((tab) => {
      tab.addEventListener("click", () => {
        const targetId = tab.dataset.tab;
        const url = new URL(window.location.href);
        url.searchParams.set("tab", targetId);
        window.location.href = url.toString();
      });
    });
  }

  // ====== BIO EDIT: toggle giữa view / edit ======
  function toggleBioEdit(editMode) {
    const view = document.getElementById("bioView");
    const edit = document.getElementById("bioEdit");
    const pencil = document.getElementById("bioEditButton");
    const actions = document.getElementById("bioActions");
    const textarea = document.getElementById("bioTextarea");
    const bioText = document.getElementById("bioText");

    if (!view || !edit || !pencil || !actions) return;

    if (editMode) {
      if (bioText && textarea) {
        textarea.value = bioText.textContent.trim();
      }
      view.style.display = "none";
      edit.style.display = "block";
      pencil.style.display = "none";
      actions.style.display = "flex";
    } else {
      view.style.display = "block";
      edit.style.display = "none";
      pencil.style.display = "flex";
      actions.style.display = "none";
    }
  }
  window.toggleBioEdit = toggleBioEdit;
  toggleBioEdit(false);

  // ====== CLICKABLE POST / COMMENT / HISTORY / VOTED ======
  function initClickable(selector, urlAttr) {
    document.querySelectorAll(selector).forEach((el) => {
      el.addEventListener("click", (e) => {
        if (
          e.target.closest(".stop-redirect") ||
          e.target.closest("button") ||
          e.target.closest("a") ||
          e.target.closest("form") ||
          e.target.closest("textarea")
        ) {
          return;
        }
        const url = el.dataset[urlAttr];
        if (url) window.location.href = url;
      });
    });
  }
  // post: data-url
  document
    .querySelectorAll(".clickable-post")
    .forEach((box) =>
      box.addEventListener("click", (e) => {
        if (
          e.target.closest(".stop-redirect") ||
          e.target.closest(".action-btn") ||
          e.target.closest("a") ||
          e.target.closest("form")
        )
          return;
        const url = box.dataset.url;
        if (url) window.location.href = url;
      })
    );
  // comments/history/voted
  initClickable(".comment-clickable", "url");
  initClickable(".clickable-history", "url");
  initClickable(".clickable-voted", "url");

  // ====== LOAD MORE + SEARCH + DATE FILTER (POSTS TAB) ======
  const postsContainer = document.getElementById("posts");
  if (postsContainer) {
    const posts = Array.from(
      postsContainer.querySelectorAll(".profile-post")
    );
    const LOAD_COUNT = 5;
    let expanded = false;

    // Ẩn bớt khi chưa load thêm
    posts.forEach((post, index) => {
      if (index >= LOAD_COUNT) post.style.display = "none";
    });

    const loadMoreBtn = document.getElementById("load-more-posts");

    function resetLoadMoreView() {
      posts.forEach((post, index) => {
        const titleEl = post.querySelector(".post-title");
        if (titleEl && titleEl.dataset.original) {
          titleEl.innerHTML = titleEl.dataset.original;
        }
        post.style.display =
          index < LOAD_COUNT || expanded ? "" : "none";
      });
      if (loadMoreBtn && posts.length > LOAD_COUNT) {
        loadMoreBtn.style.display = "inline-flex";
        loadMoreBtn.textContent = expanded
          ? "Thu gọn"
          : "Xem thêm bài viết";
      }
    }

    if (loadMoreBtn) {
      if (posts.length <= LOAD_COUNT) {
        loadMoreBtn.style.display = "none";
      } else {
        loadMoreBtn.addEventListener("click", function (e) {
          e.stopPropagation();
          if (!expanded) {
            posts.forEach((post) => (post.style.display = ""));
            expanded = true;
            loadMoreBtn.textContent = "Thu gọn";
          } else {
            expanded = false;
            resetLoadMoreView();
            posts[0]?.scrollIntoView({
              behavior: "smooth",
              block: "start",
            });
          }
        });
      }
    }

    const postsSearchInput = document.getElementById("postsSearch");
    const postsDateInput = document.getElementById("postsDate");
    const postsDateBtn = document.getElementById("postsDateBtn");

    function applyPostsFilter() {
      const q = (postsSearchInput?.value || "").trim().toLowerCase();
      const date = (postsDateInput?.value || "").trim();
      const isFiltering = q || date;

      if (!isFiltering) {
        // không filter -> quay lại load-more
        resetLoadMoreView();
        return;
      }

      // đang filter -> show full, ẩn nút load-more
      if (loadMoreBtn) loadMoreBtn.style.display = "none";

      posts.forEach((post) => {
        const titleEl = post.querySelector(".post-title");
        if (!titleEl) {
          post.style.display = "none";
          return;
        }

        if (!titleEl.dataset.original) {
          titleEl.dataset.original = titleEl.textContent;
        }
        const original = titleEl.dataset.original;
        const lower = original.toLowerCase();

        let matchTitle = true;
        let highlightHtml = original;

        if (q) {
          const idx = lower.indexOf(q);
          if (idx === -1) {
            matchTitle = false;
          } else {
            const before = original.slice(0, idx);
            const match = original.slice(idx, idx + q.length);
            const after = original.slice(idx + q.length);
            highlightHtml =
              before +
              '<span class="posts-highlight">' +
              match +
              "</span>" +
              after;
          }
        }

        let matchDate = true;
        if (date) {
          const postDate = post.dataset.date || "";
          matchDate = postDate === date;
        }

        if (matchTitle && matchDate) {
          post.style.display = "";
          titleEl.innerHTML = highlightHtml;
        } else {
          post.style.display = "none";
          titleEl.innerHTML = original;
        }
      });
    }

    postsSearchInput &&
      postsSearchInput.addEventListener("input", applyPostsFilter);
    postsDateInput &&
      postsDateInput.addEventListener("change", applyPostsFilter);
    postsDateBtn &&
      postsDateBtn.addEventListener("click", function (e) {
        e.preventDefault();
        applyPostsFilter();
      });
  }

  // ====== LẤY CSRF TOKEN ======
  function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== "") {
      const cookies = document.cookie.split(";");
      for (let i = 0; i < cookies.length; i++) {
        const cookie = cookies[i].trim();
        if (cookie.substring(0, name.length + 1) === name + "=") {
          cookieValue = decodeURIComponent(
            cookie.substring(name.length + 1)
          );
          break;
        }
      }
    }
    return cookieValue;
  }
  const csrftoken = getCookie("csrftoken");

  // ====== VOTE AJAX ======
  document.querySelectorAll(".post-vote-form").forEach((form) => {
    const upBtn = form.querySelector('button[name="value"][value="up"]');
    const downBtn = form.querySelector(
      'button[name="value"][value="down"]'
    );
    const upSpan = upBtn ? upBtn.querySelector("span") : null;
    const downSpan = downBtn ? downBtn.querySelector("span") : null;

    function sendVote(value) {
      if (!form.action) return;
      fetch(form.action, {
        method: "POST",
        headers: {
          "X-CSRFToken": csrftoken,
          "X-Requested-With": "XMLHttpRequest",
          "Content-Type": "application/x-www-form-urlencoded",
        },
        body: new URLSearchParams({ value }),
      })
        .then((res) => {
          const ct = res.headers.get("content-type") || "";
          if (ct.includes("application/json")) return res.json();
          form.submit();
          return null;
        })
        .then((data) => {
          if (!data) return;
          if (typeof data.upvotes !== "undefined" && upSpan) {
            upSpan.textContent = data.upvotes;
          }
          if (typeof data.downvotes !== "undefined" && downSpan) {
            downSpan.textContent = data.downvotes;
          }
        })
        .catch((err) => {
          console.error("Vote error:", err);
          form.submit();
        });
    }

    upBtn &&
      upBtn.addEventListener("click", (e) => {
        e.preventDefault();
        e.stopPropagation();
        sendVote("up");
      });
    downBtn &&
      downBtn.addEventListener("click", (e) => {
        e.preventDefault();
        e.stopPropagation();
        sendVote("down");
      });
  });

  // ====== BOOKMARK AJAX ======
  document.querySelectorAll(".bookmark-form").forEach((form) => {
    const btn = form.querySelector(".btn-bookmark");
    if (!btn) return;
    const icon = btn.querySelector("i");

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      e.stopPropagation();
      if (!form.action) return;

      fetch(form.action, {
        method: "POST",
        headers: {
          "X-CSRFToken": csrftoken,
          "X-Requested-With": "XMLHttpRequest",
          "Content-Type": "application/x-www-form-urlencoded",
        },
        body: new URLSearchParams(),
      })
        .then((res) => {
          const ct = res.headers.get("content-type") || "";
          if (ct.includes("application/json")) return res.json();
          form.submit();
          return null;
        })
        .then((data) => {
          if (!data) return;
          const isSaved = !!data.saved;
          if (icon) {
            if (isSaved) {
              icon.classList.remove("fa-regular");
              icon.classList.add("fa-solid");
            } else {
              icon.classList.remove("fa-solid");
              icon.classList.add("fa-regular");
            }
          }
          if (!isSaved) {
            const savedCard = form.closest(".saved-card");
            savedCard && savedCard.remove();
          }
        })
        .catch((err) => {
          console.error("Bookmark error:", err);
          form.submit();
        });
    });
  });

  // ====== CHẶN NỔI BỌT CÁC PHẦN TỬ stop-redirect ======
  document.querySelectorAll(".stop-redirect").forEach((el) => {
    el.addEventListener("click", (event) => event.stopPropagation());
  });

  // ====== INLINE EDIT / DELETE COMMENT ======
  document.querySelectorAll("#comments .item").forEach((item) => {
    const textEl = item.querySelector(".comment-text");
    const editBox = item.querySelector(".comment-edit-box");
    if (!textEl || !editBox) return;

    const textarea = editBox.querySelector(".comment-edit-textarea");
    const saveBtn = editBox.querySelector(".comment-save-btn");
    const cancelBtn = editBox.querySelector(".comment-cancel-btn");
    const editBtn = item.querySelector(".btn-comment-edit");
    const deleteBtn = item.querySelector(".btn-comment-delete");

    editBtn &&
      editBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        textarea.value = textEl.textContent.trim();
        textEl.style.display = "none";
        editBox.style.display = "block";
      });

    cancelBtn &&
      cancelBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        editBox.style.display = "none";
        textEl.style.display = "block";
      });

    if (saveBtn) {
      const editUrl = saveBtn.dataset.editUrl;
      if (editUrl) {
        saveBtn.addEventListener("click", (e) => {
          e.stopPropagation();
          const newContent = textarea.value.trim();
          if (!newContent) {
            alert("Nội dung bình luận không được để trống.");
            return;
          }

          fetch(editUrl, {
            method: "POST",
            headers: {
              "X-CSRFToken": csrftoken,
              "X-Requested-With": "XMLHttpRequest",
              "Content-Type": "application/x-www-form-urlencoded",
            },
            body: new URLSearchParams({ content: newContent }),
          })
            .then((res) => res.json())
            .then((data) => {
              if (!data.ok) {
                alert(data.error || "Không lưu được bình luận.");
                return;
              }
              textEl.textContent = data.content;
              editBox.style.display = "none";
              textEl.style.display = "block";
            })
            .catch((err) => {
              console.error("Edit comment error:", err);
              alert("Có lỗi xảy ra khi lưu bình luận.");
            });
        });
      }
    }

    if (deleteBtn) {
      const deleteUrl = deleteBtn.dataset.deleteUrl;
      if (deleteUrl) {
        deleteBtn.addEventListener("click", (e) => {
          e.stopPropagation();
          if (
            !confirm("Bạn có chắc chắn muốn xoá bình luận này?")
          )
            return;

          fetch(deleteUrl, {
            method: "POST",
            headers: {
              "X-CSRFToken": csrftoken,
              "X-Requested-With": "XMLHttpRequest",
              "Content-Type": "application/x-www-form-urlencoded",
            },
            body: new URLSearchParams(),
          })
            .then((res) => res.json())
            .then((data) => {
              if (data.ok) {
                item.remove();
              } else {
                alert("Không xoá được bình luận.");
              }
            })
            .catch((err) => {
              console.error("Delete comment error:", err);
              alert("Có lỗi xảy ra khi xoá bình luận.");
            });
        });
      }
    }
  });

  // ====== SEARCH HISTORY + HIGHLIGHT ======
  const historySearchInput = document.getElementById("historySearch");
  if (historySearchInput) {
    historySearchInput.addEventListener("input", function () {
      const q = this.value.trim().toLowerCase();
      const items = document.querySelectorAll(
        "#history .history-item"
      );

      items.forEach((item) => {
        const titleEl = item.querySelector(".history-title");
        if (!titleEl) return;

        if (!titleEl.dataset.original) {
          titleEl.dataset.original = titleEl.textContent;
        }
        const original = titleEl.dataset.original;
        const lower = original.toLowerCase();

        if (!q) {
          item.style.display = "";
          titleEl.innerHTML = original;
          return;
        }

        const idx = lower.indexOf(q);
        if (idx === -1) {
          item.style.display = "none";
          titleEl.innerHTML = original;
          return;
        }

        item.style.display = "";
        const before = original.slice(0, idx);
        const match = original.slice(idx, idx + q.length);
        const after = original.slice(idx + q.length);
        titleEl.innerHTML =
          before +
          '<span class="history-highlight">' +
          match +
          "</span>" +
          after;
      });
    });
  }

  // ====== SEARCH + DATE FILTER BOOKMARKED ======
  const savedContainer = document.getElementById("saved");
  if (savedContainer) {
    const savedPosts = Array.from(
      savedContainer.querySelectorAll(".saved-card")
    );

    const savedSearchInput = document.getElementById("savedSearch");
    const savedDateInput = document.getElementById("savedDate");
    const savedDateBtn = document.getElementById("savedDateBtn");

    function applySavedFilter() {
      const q = (savedSearchInput?.value || "")
        .trim()
        .toLowerCase();
      const date = (savedDateInput?.value || "").trim();

      savedPosts.forEach((card) => {
        const titleEl = card.querySelector(".post-title");
        if (!titleEl) return;

        if (!titleEl.dataset.original) {
          titleEl.dataset.original = titleEl.textContent;
        }
        const original = titleEl.dataset.original;
        const lower = original.toLowerCase();
        const cardDate = card.dataset.date || "";

        let matchTitle = true;
        let matchDate = true;

        if (q) {
          const idx = lower.indexOf(q);
          if (idx === -1) {
            matchTitle = false;
          } else {
            const before = original.slice(0, idx);
            const match = original.slice(idx, idx + q.length);
            const after = original.slice(idx + q.length);
            titleEl.innerHTML =
              before +
              '<span class="posts-highlight">' +
              match +
              "</span>" +
              after;
          }
        } else {
          titleEl.innerHTML = original;
        }

        if (date) {
          matchDate = cardDate === date;
        }

        card.style.display =
          matchTitle && matchDate ? "" : "none";
      });
    }

    savedSearchInput &&
      savedSearchInput.addEventListener("input", applySavedFilter);
    savedDateInput &&
      savedDateInput.addEventListener("change", applySavedFilter);
    savedDateBtn &&
      savedDateBtn.addEventListener("click", function (e) {
        e.preventDefault();
        applySavedFilter();
      });
  }

  // ====== COLLAPSIBLE FILTER PANEL ======
  function initFilterPanel(panelId) {
    const panel = document.getElementById(panelId);
    if (!panel) return;

    const header = panel.querySelector(".filter-header");
    const body = panel.querySelector(".filter-body");
    const arrowIcon = panel.querySelector(
      ".filter-header-arrow i"
    );

    if (!header || !body) return;

    panel.classList.remove("open");
    body.style.display = "none";

    header.addEventListener("click", function (e) {
      e.preventDefault();
      const isOpen = panel.classList.toggle("open");
      body.style.display = isOpen ? "block" : "none";
      if (arrowIcon) {
        arrowIcon.style.transform = isOpen
          ? "rotate(180deg)"
          : "rotate(0deg)";
      }
    });
  }

  initFilterPanel("postsFilterPanel");
  initFilterPanel("savedFilterPanel");
  initFilterPanel("historyFilterPanel");

  // ====== FOLLOW BUTTON ======
  const followBtn = document.getElementById("followBtn");
  if (followBtn && followBtn.dataset.url) {
    followBtn.addEventListener("click", function () {
      fetch(followBtn.dataset.url, {
        method: "POST",
        headers: {
          "X-CSRFToken": getCookie("csrftoken"),
          "X-Requested-With": "XMLHttpRequest",
        },
      })
        .then((res) => res.json())
        .then((data) => {
          if (data.following) {
            followBtn.textContent = "✔ Following";
            followBtn.classList.add("following");
          } else {
            followBtn.textContent = "+ Follow";
            followBtn.classList.remove("following");
          }
        })
        .catch((err) => console.error("Follow error:", err));
    });
  }
  // ====== ⭐ LOGIC LOAD MORE/COLLAPSE TOPICS (ĐÃ SỬA) ⭐ ======
  const showMoreTopicsBtn = document.getElementById('showMoreTopicsBtn');
  const topicsList = document.getElementById('joined-topics-list');

  const INITIAL_TOPIC_COUNT = 5;
  let topicsExpanded = false;

  if (showMoreTopicsBtn && topicsList) {
      const allTopics = topicsList.querySelectorAll('li');

      // Hàm thiết lập lại trạng thái ban đầu cho Topics (Hiển thị 5 mục)
      function resetTopicView() {
          allTopics.forEach((topic, index) => {
              // Sử dụng 'flex' vì .topic-list-item là display: flex
              topic.style.display = index < INITIAL_TOPIC_COUNT ? 'flex' : 'none';
          });

          showMoreTopicsBtn.style.display = 'block';

          // Cập nhật text hiển thị số mục còn lại (Dựa trên allTopics.length)
          const remainingCount = allTopics.length - INITIAL_TOPIC_COUNT;
          showMoreTopicsBtn.textContent = remainingCount > 0 ? `Xem thêm Topics (${remainingCount})` : `Thu gọn`;

          topicsExpanded = false;
      }

      if (allTopics.length > INITIAL_TOPIC_COUNT) {
          // Khởi tạo trạng thái ban đầu (ẩn các mục thừa)
          resetTopicView();
      } else {
          showMoreTopicsBtn.style.display = 'none'; // Không cần nút nếu <= 5 mục
      }

      showMoreTopicsBtn.addEventListener('click', function(e) {
          e.preventDefault();

          if (!topicsExpanded) {
              // --- MỞ RỘNG (EXPAND) ---
              allTopics.forEach(topic => {
                  topic.style.display = 'flex'; // Hiện tất cả
              });

              topicsExpanded = true;
              showMoreTopicsBtn.textContent = "Thu gọn";
          } else {
              // --- THU GỌN (COLLAPSE) ---
              resetTopicView();

              // Cuộn nhẹ lên đầu danh sách Topics
              topicsList.scrollIntoView({
                  behavior: "smooth",
                  block: "start",
              });
          }
      });
  }
});
