const analyticsConsentScript = document.createElement("script");
analyticsConsentScript.src = new URL("analytics-consent.js", document.currentScript.src).href;
analyticsConsentScript.defer = true;
document.head.appendChild(analyticsConsentScript);

document.documentElement.classList.add("js-ready");

const siteHeader = document.querySelector(".site-header");
const navToggle = document.querySelector(".nav-toggle");
const siteNav = document.getElementById("site-nav");

if (siteHeader && navToggle && siteNav) {
  navToggle.addEventListener("click", () => {
    const isOpen = siteHeader.classList.toggle("nav-open");
    navToggle.setAttribute("aria-expanded", String(isOpen));
  });

  siteNav.addEventListener("click", (event) => {
    if (event.target.closest("a")) {
      siteHeader.classList.remove("nav-open");
      navToggle.setAttribute("aria-expanded", "false");
    }
  });
}

// Keep the navigation bar cleanly pinned to the top once scrolled past it (separate spacer + hysteresis = zero flicker).
if (siteHeader && siteNav) {
  const spacer = document.createElement("div");
  spacer.className = "site-nav-spacer";
  spacer.setAttribute("aria-hidden", "true");
  siteNav.parentNode?.insertBefore(spacer, siteNav);

  let isStuck = false;
  let stickThreshold = 0;

  const measureThreshold = () => {
    const anchor = isStuck ? spacer : siteNav;
    stickThreshold = anchor.getBoundingClientRect().top + window.scrollY;
  };

  const updateSticky = () => {
    if (window.innerWidth <= 720) {
      if (isStuck) {
        isStuck = false;
        siteNav.classList.remove("site-nav--stuck");
        spacer.style.height = "0px";
      }
      return;
    }
    const y = window.scrollY;
    if (!isStuck && y > stickThreshold + 6) {
      spacer.style.height = `${siteNav.offsetHeight + 20}px`;
      siteNav.classList.add("site-nav--stuck");
      isStuck = true;
    } else if (isStuck && y < stickThreshold - 6) {
      siteNav.classList.remove("site-nav--stuck");
      spacer.style.height = "0px";
      isStuck = false;
    }
  };

  measureThreshold();
  updateSticky();
  window.addEventListener("scroll", updateSticky, { passive: true });
  window.addEventListener("resize", () => {
    measureThreshold();
    updateSticky();
  }, { passive: true });
}

// Mark the current section (including parent dropdown buttons on subpages) across every page.
const currentPath = window.location.pathname.replace(/index\.html$/, "");
siteNav?.querySelectorAll("a").forEach((link) => {
  if (!link.href || link.hash) return;
  const linkPath = new URL(link.href, window.location.href).pathname.replace(/index\.html$/, "");
  const isExact = linkPath === currentPath;
  const isHomeLink = linkPath === "/" || linkPath.endsWith("/hessen-aktuell/");
  const isTopSection =
    !isHomeLink &&
    (link.parentElement === siteNav || link.parentElement?.classList.contains("nav-dropdown")) &&
    currentPath.startsWith(linkPath);
  if (isExact || isTopSection) {
    link.setAttribute("aria-current", "page");
  }
});

const jobSearch = document.getElementById("job-search");
const jobCity = document.getElementById("job-city");
const jobCategory = document.getElementById("job-category");
const jobSort = document.getElementById("job-sort");
const jobReset = document.getElementById("job-filter-reset");
const jobList = document.getElementById("jobs-list");
const jobCards = Array.from(document.querySelectorAll("[data-job-search]"));
jobCards.forEach((card, idx) => {
  card.dataset.jobOrder = String(idx);
});
const jobResultCount = document.getElementById("job-result-count");
const jobResultLabel = document.getElementById("job-result-label");
const jobEmpty = document.getElementById("jobs-empty");
const jobPagination = document.getElementById("job-pagination");
const jobPageFirst = document.getElementById("job-page-first");
const jobPagePrev = document.getElementById("job-page-prev");
const jobPageNext = document.getElementById("job-page-next");
const jobPageLast = document.getElementById("job-page-last");
const jobPageStatus = document.getElementById("job-page-status");
const jobPageSize = Number(jobList?.dataset.pageSize || 8);
let jobCurrentPage = 1;
let jobTotalPages = 1;

const normalizeFilterText = (value) =>
  value
    .toLocaleLowerCase("de")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/\s+/g, " ")
    .trim();

const applyJobFilters = ({ resetPage = false, scrollToResults = false } = {}) => {
  if (!jobList) {
    return;
  }
  if (resetPage) {
    jobCurrentPage = 1;
  }

  const query = normalizeFilterText(jobSearch?.value || "");
  const city = jobCity?.value || "";
  const category = jobCategory?.value || "";
  const sortMode = jobSort?.value || "default";

  const orderedCards = [...jobCards].sort((a, b) => {
    if (sortMode === "default") {
      const fa = a.dataset.jobFirstSeen || "0000-00-00";
      const fb = b.dataset.jobFirstSeen || "0000-00-00";
      if (fa !== fb) return fb.localeCompare(fa);
    } else if (sortMode === "deadline") {
      const da = a.dataset.jobDeadline || "9999-12-31";
      const db = b.dataset.jobDeadline || "9999-12-31";
      if (da !== db) return da.localeCompare(db);
    } else if (sortMode === "title") {
      const ta = a.dataset.jobTitle || "";
      const tb = b.dataset.jobTitle || "";
      const cmp = ta.localeCompare(tb, "de");
      if (cmp !== 0) return cmp;
    }
    return Number(a.dataset.jobOrder || 0) - Number(b.dataset.jobOrder || 0);
  });
  orderedCards.forEach((card) => jobList.appendChild(card));

  const matchingCards = orderedCards.filter((card) => {
    const matchesQuery = !query || card.dataset.jobSearch.includes(query);
    const matchesCity = !city || card.dataset.jobCity === city;
    const matchesCategory = !category || card.dataset.jobCategory === category;
    return matchesQuery && matchesCity && matchesCategory;
  });
  const totalMatches = matchingCards.length;
  jobTotalPages = Math.max(1, Math.ceil(totalMatches / jobPageSize));
  jobCurrentPage = Math.min(Math.max(1, jobCurrentPage), jobTotalPages);
  const pageStart = (jobCurrentPage - 1) * jobPageSize;
  const pageCards = new Set(
    matchingCards.slice(pageStart, pageStart + jobPageSize)
  );
  orderedCards.forEach((card) => {
    card.hidden = !pageCards.has(card);
  });

  if (jobResultCount) {
    jobResultCount.textContent = String(totalMatches);
  }
  if (jobResultLabel) {
    jobResultLabel.textContent =
      totalMatches === 1 ? "Stelle gefunden" : "Stellen gefunden";
  }
  if (jobEmpty) {
    jobEmpty.hidden = totalMatches !== 0;
  }
  if (jobPagination) {
    jobPagination.hidden = totalMatches <= jobPageSize;
  }
  if (jobPageStatus) {
    jobPageStatus.textContent = `Seite ${jobCurrentPage} von ${jobTotalPages}`;
  }
  if (jobPageFirst) {
    jobPageFirst.disabled = jobCurrentPage <= 1;
  }
  if (jobPagePrev) {
    jobPagePrev.disabled = jobCurrentPage <= 1;
  }
  if (jobPageNext) {
    jobPageNext.disabled = jobCurrentPage >= jobTotalPages;
  }
  if (jobPageLast) {
    jobPageLast.disabled = jobCurrentPage >= jobTotalPages;
  }
  if (scrollToResults) {
    document.querySelector(".jobs-result-line")?.scrollIntoView({
      behavior: "smooth",
      block: "start",
    });
  }
};

if (jobList) {
  jobSearch?.addEventListener("input", () => applyJobFilters({ resetPage: true }));
  jobCity?.addEventListener("change", () => applyJobFilters({ resetPage: true }));
  jobCategory?.addEventListener("change", () => applyJobFilters({ resetPage: true }));
  jobSort?.addEventListener("change", () => applyJobFilters({ resetPage: true }));

  jobReset?.addEventListener("click", () => {
    if (jobSearch) jobSearch.value = "";
    if (jobCity) jobCity.value = "";
    if (jobCategory) jobCategory.value = "";
    if (jobSort) jobSort.value = "default";
    applyJobFilters({ resetPage: true });
    jobSearch?.focus();
  });

  jobPageFirst?.addEventListener("click", () => {
    jobCurrentPage = 1;
    applyJobFilters({ scrollToResults: true });
  });
  jobPagePrev?.addEventListener("click", () => {
    jobCurrentPage -= 1;
    applyJobFilters({ scrollToResults: true });
  });
  jobPageNext?.addEventListener("click", () => {
    jobCurrentPage += 1;
    applyJobFilters({ scrollToResults: true });
  });
  jobPageLast?.addEventListener("click", () => {
    jobCurrentPage = jobTotalPages;
    applyJobFilters({ scrollToResults: true });
  });

  applyJobFilters();
}
