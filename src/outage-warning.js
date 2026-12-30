(() => {
  const minute = 60000,
    ttl = 30 * minute,
    retryAfter = minute,
    configFile = "/outage-warning-br.json",
    gfsBase = "https://api.open-meteo.com/v1/gfs",
    gfsModel = "gfs_seamless",
    gfsDocs = "https://open-meteo.com/en/docs/gfs-api",
    aneelDocs = "https://dadosabertos.aneel.gov.br/",
    maxCoordDiff = 0.35;

  const brDayFmt = new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Sao_Paulo",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  });

  const parseConfig = (body) => {
    if (
      !Number.isInteger(body?.year) ||
      !body.cities ||
      typeof body.cities !== "object" ||
      Array.isArray(body.cities)
    )
      throw Error("Unreadable wind warning table");
    const cities = {};
    for (const [id, pair] of Object.entries(body.cities)) {
      if (
        !/^\d{7}$/.test(id) ||
        !Array.isArray(pair) ||
        pair.length !== 2 ||
        !pair.every((v) => Number.isFinite(v) && v >= 20 && v <= 120)
      )
        throw Error("Unreadable city threshold");
      cities[id] = [pair[0], pair[1]];
    }
    if (!Object.keys(cities).length) throw Error("No cities in wind warning table");
    return { year: body.year, cities };
  };

  const forecastUrl = (lat, lng) => {
    if (!Number.isFinite(lat) || !Number.isFinite(lng))
      throw Error("Invalid coordinates");
    const params = new URLSearchParams({
      latitude: lat.toFixed(4),
      longitude: lng.toFixed(4),
      daily: "wind_gusts_10m_max",
      models: gfsModel,
      wind_speed_unit: "kmh",
      timezone: "America/Sao_Paulo",
      forecast_days: "4",
    });
    return gfsBase + "?" + params.toString();
  };

  // Format a timestamp as YYYY-MM-DD in America/Sao_Paulo calendar time, then add calendar days.
  const brazilDate = (ms, addDays = 0) => {
    const [y, m, d] = brDayFmt.format(new Date(ms)).split("-").map(Number);
    return new Date(Date.UTC(y, m - 1, d + addDays)).toISOString().slice(0, 10);
  };

  const parseForecast = (body, lat, lng) => {
    if (body?.daily_units?.wind_gusts_10m_max !== "km/h")
      throw Error("Unexpected wind gust unit");
    if (lat != null && lng != null) {
      if (
        !Number.isFinite(body?.latitude) ||
        !Number.isFinite(body?.longitude) ||
        Math.abs(body.latitude - lat) > maxCoordDiff ||
        Math.abs(body.longitude - lng) > maxCoordDiff
      )
        throw Error("Forecast coordinates do not match city");
    }
    const times = body?.daily?.time,
      gusts = body?.daily?.wind_gusts_10m_max;
    if (!Array.isArray(times) || !Array.isArray(gusts) || times.length !== gusts.length)
      throw Error("Unreadable GFS forecast");
    const byDay = {};
    for (let i = 0; i < times.length; i++) {
      const day = String(times[i] || ""),
        val = gusts[i];
      if (!/^\d{4}-\d\d-\d\d$/.test(day)) continue;
      if (Number.isFinite(val) && val >= 0 && val < 400) byDay[day] = val;
    }
    if (!Object.keys(byDay).length) throw Error("No valid gust values");
    return byDay;
  };

  const evaluate = (thresholds, byDay, nowMs) => {
    const [level24, level48] = thresholds,
      d1 = brazilDate(nowMs, 1),
      d2 = brazilDate(nowMs, 2),
      g1 = Object.hasOwn(byDay, d1) ? byDay[d1] : null,
      g2 = Object.hasOwn(byDay, d2) ? byDay[d2] : null;
    if (g1 == null && g2 == null) throw Error("Forecast missing next two days");
    const days = [
      { lead: 24, date: d1, gust: g1, level: level24, alert: g1 != null && g1 >= level24 },
      { lead: 48, date: d2, gust: g2, level: level48, alert: g2 != null && g2 >= level48 },
    ];
    return {
      active: days.some((d) => d.alert),
      incomplete: days.some((d) => d.gust == null),
      days,
    };
  };

  const fmtDay = (iso, locale) =>
    new Date(iso + "T12:00:00Z").toLocaleDateString(locale, {
      timeZone: "UTC",
      day: "numeric",
      month: "short",
    });

  const fmtSpeed = (val, locale) =>
    val.toLocaleString(locale, {
      minimumFractionDigits: 0,
      maximumFractionDigits: 1,
    }) + " km/h";

  const renderResult = (cityId, year, result, checkedAt, { t, locale, stamp, ext, open }) => {
    const loc = locale(),
      title =
        '<h2 class="near">' +
        t("Vento e quedas de energia", "Wind and power outages") +
        "</h2>",
      shortLead = (d) =>
        d.lead === 24 ? t("amanhã", "tomorrow") : t("depois de amanhã", "the day after tomorrow"),
      leadName = (d) =>
        (d.lead === 24 ? t("Amanhã", "Tomorrow") : t("Depois de amanhã", "Day after tomorrow")) +
        " (" +
        fmtDay(d.date, loc) +
        ")",
      dayLines = result.days.map((d) =>
        d.gust == null
          ? leadName(d) + ": " + t("previsão indisponível", "forecast unavailable")
          : leadName(d) +
            ": " +
            t("rajadas previstas de até ", "forecast gusts up to ") +
            "<b>" +
            fmtSpeed(d.gust, loc) +
            "</b>" +
            t(" (nível da cidade no GFS: ", " (GFS city level: ") +
            fmtSpeed(d.level, loc) +
            ")" +
            (d.alert ? t(" · aviso", " · warning") : ""),
      ),
      missing = result.days.find((d) => d.gust == null),
      available = result.days.find((d) => d.gust != null);

    let summary;
    if (result.active) {
      const hit = result.days
        .filter((d) => d.alert)
        .map((d) => leadName(d) + " · " + fmtSpeed(d.gust, loc))
        .join("<br>");
      const gapNote = missing
        ? "<p>" +
          t(
            `A previsão para ${shortLead(missing)} está indisponível.`,
            `The forecast for ${shortLead(missing)} is unavailable.`,
          ) +
          "</p>"
        : "";
      summary =
        '<div class="wind-alert"><p><b>' +
        t("Previsão de vento forte.", "Strong wind forecast.") +
        "</b> " +
        t(
          "Uma queda grande de energia é mais provável do que em um dia comum, mas a maioria destes avisos passa sem queda.",
          "A large outage is more likely than on a normal day, but most of these alerts pass without one.",
        ) +
        "</p><p>" +
        hit +
        "</p>" +
        gapNote +
        "</div>";
    } else if (result.incomplete && available && missing) {
      summary =
        "<p>" +
        t(
          `Sem aviso de vento forte para ${shortLead(available)}; a previsão para ${shortLead(missing)} está indisponível. A maioria das quedas grandes ocorre sem aviso.`,
          `No strong-wind warning for ${shortLead(available)}; the forecast for ${shortLead(missing)} is unavailable. Most large outages happen without one.`,
        ) +
        "</p>";
    } else {
      summary =
        "<p>" +
        t(
          "Sem aviso de vento forte para amanhã ou depois. A maioria das quedas grandes ocorre sem aviso.",
          "No strong-wind warning for tomorrow or the day after. Most large outages happen without one.",
        ) +
        "</p>";
    }

    const details = [
      ...dayLines,
      t(
        "Avalia apenas amanhã e depois de amanhã (não hoje). Para hoje, consulte os relatos ao vivo e os avisos do INMET.",
        "Checks tomorrow and the day after only (not today). For today, check live reports and INMET warnings.",
      ),
      t(
        "No teste de 2025–2026 em 33 cidades do Sul e Sudeste, cerca de três em cada quatro dias de queda grande ocorreram sem aviso de vento.",
        "In the 2025–2026 test across 33 South and Southeast cities, about three in four large outage days had no wind warning.",
      ),
      t(
        `Os níveis usam a grade global do NOAA GFS (~25 km), que costuma marcar valores menores que rajadas locais em cidades serranas ou costeiras. Cada nível corresponde aos 10 dias de maior vento de ${year} por horizonte (em 2025–2026, cerca de 14 avisos por ano por horizonte, ou ~24 dias por ano somando os dois dias), testados nos registros da ANEEL. Não dispara notificações por e-mail.`,
        `Levels use the coarse NOAA GFS grid (~25 km), which often reads lower than local gusts in hilly or coastal cities. Each level matches the top 10 forecast days of ${year} per lead (realized 2025–2026 rate: about 14 alerts a year per lead, or ~24 days a year across both days), tested on ANEEL records. Never triggers email alerts.`,
      ),
    ];
    const checkedNote =
      checkedAt && stamp
        ? t("Consulta em ", "Checked ") + stamp(checkedAt) + " · "
        : "";

    return (
      title +
      '<div id="outageWarn">' +
      summary +
      '<details class="projection" data-city="' +
      cityId +
      '"' +
      (open ? " open" : "") +
      "><summary>" +
      t("Ver detalhes", "View details") +
      '</summary><p class="explain">' +
      details.join('</p><p class="explain">') +
      "<br>" +
      checkedNote +
      ext(gfsDocs, "Open-Meteo GFS") +
      " · " +
      ext(aneelDocs, "ANEEL") +
      "</p></details></div>"
    );
  };

  const makeDefaultFetchJson = (signal) => async (url) => {
    const opts = {
      credentials: "omit",
      referrerPolicy: "no-referrer",
    };
    const timeout =
      typeof AbortSignal !== "undefined" && AbortSignal.timeout
        ? AbortSignal.timeout(15000)
        : null;
    if (signal && timeout && AbortSignal.any)
      opts.signal = AbortSignal.any([signal, timeout]);
    else if (timeout) opts.signal = timeout;
    else if (signal) opts.signal = signal;
    const response = await fetch(url, opts);
    if (!response.ok) throw Error("HTTP " + response.status);
    return response.json();
  };

  window.geowatchOutageWarning = ({
    get,
    fetchJson,
    signal,
    t,
    locale,
    stamp,
    ext,
    onUpdate,
    now = Date.now,
  }) => {
    const readJson = fetchJson || makeDefaultFetchJson(signal);
    let book = null,
      bookState = "",
      bookFailedAt = 0;
    const cache = new Map(),
      pending = new Set(),
      failed = new Map();

    const isFresh = (cached, nowMs) =>
      cached &&
      nowMs - cached.at < ttl &&
      brazilDate(cached.at, 0) === brazilDate(nowMs, 0);

    const loadBook = () => {
      if (book || bookState === "pending") return;
      if (bookState === "failed" && now() - bookFailedAt < retryAfter) return;
      bookState = "pending";
      get(configFile)
        .then((raw) => {
          book = parseConfig(raw);
          bookState = "ready";
          onUpdate();
        })
        .catch(() => {
          bookState = "failed";
          bookFailedAt = now();
        });
    };

    const loadCity = (city) => {
      const id = String(city.id),
        nowMs = now(),
        cached = cache.get(id);
      if (isFresh(cached, nowMs)) return;
      if (pending.has(id)) return;
      if (failed.has(id) && nowMs - failed.get(id) < retryAfter) return;
      let url;
      try {
        url = forecastUrl(city.lat, city.lng);
      } catch {
        failed.set(id, nowMs);
        return;
      }
      pending.add(id);
      readJson(url)
        .then((raw) => {
          const byDay = parseForecast(raw, city.lat, city.lng);
          cache.set(id, { at: now(), byDay });
          failed.delete(id);
        })
        .catch(() => {
          failed.set(id, now());
        })
        .finally(() => {
          pending.delete(id);
          onUpdate(id);
        });
    };

    const reset = () => {
      cache.clear();
      failed.clear();
      if (bookState === "failed") bookFailedAt = 0;
    };

    const show = (city, open = false) => {
      const id = String(city.id),
        nowMs = now();
      if (!book) {
        if (bookState === "failed" && nowMs - bookFailedAt < retryAfter) return "";
        loadBook();
        return "";
      }
      if (!Object.hasOwn(book.cities, id)) return "";
      const thresholds = book.cities[id],
        title =
          '<h2 class="near">' +
          t("Vento e quedas de energia", "Wind and power outages") +
          "</h2>",
        cached = cache.get(id);
      if (!isFresh(cached, nowMs)) {
        if (failed.has(id) && nowMs - failed.get(id) < retryAfter) {
          return (
            title +
            '<p id="outageWarn">' +
            t("Previsão indisponível agora.", "Forecast unavailable right now.") +
            "</p>"
          );
        }
        loadCity(city);
        if (failed.has(id) && !pending.has(id)) {
          return (
            title +
            '<p id="outageWarn">' +
            t("Previsão indisponível agora.", "Forecast unavailable right now.") +
            "</p>"
          );
        }
        return (
          title +
          '<p id="outageWarn">' +
          t("Carregando previsão de vento…", "Loading wind forecast…") +
          "</p>"
        );
      }
      try {
        const result = evaluate(thresholds, cached.byDay, nowMs);
        return renderResult(id, book.year, result, cached.at, {
          t,
          locale,
          stamp,
          ext,
          open,
        });
      } catch {
        return (
          title +
          '<p id="outageWarn">' +
          t("Previsão indisponível agora.", "Forecast unavailable right now.") +
          "</p>"
        );
      }
    };

    return { show, reset };
  };

  window.geowatchOutageWarning.test = {
    parseConfig,
    forecastUrl,
    brazilDate,
    parseForecast,
    evaluate,
    renderResult,
  };
})();
