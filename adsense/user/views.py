from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponseBadRequest
from django.utils import timezone
import socket, time, re, requests
from urllib.parse import urlparse
from .models import DomainCheck, ContactMessage
from django.contrib import messages
# Regex for domain validation
DOMAIN_REGEX = re.compile(r'^[a-zA-Z0-9.-]{3,255}$')


def validate_domain(domain):
    """
    Ensure input is a valid domain name or full URL.
    Extracts clean domain (like 'example.com') from URLs.
    Returns (is_valid, clean_domain)
    """
    domain = domain.strip().lower()

    # --- Handle full URLs ---
    parsed = urlparse(domain)
    if parsed.scheme in ("http", "https", "ftp"):
        domain = parsed.netloc or parsed.path  # handles malformed URLs like https://example.com
    else:
        domain = domain.split("/")[0]  # remove trailing path if entered manually

    # Remove 'www.' prefix if present
    if domain.startswith("www."):
        domain = domain[4:]

    # Validate final domain
    is_valid = bool(DOMAIN_REGEX.match(domain))
    return is_valid, domain


def dns_resolve(domain):
    """Check if the domain resolves to an IP address."""
    try:
        ip = socket.gethostbyname(domain)
        return True, ip
    except socket.gaierror:
        # Unregistered domain
        return False, "Unregistered domain or DNS not found"
    except Exception as e:
        return False, str(e)


def http_head(url, timeout=6):
    """Make a HEAD request to test HTTP/HTTPS availability."""
    try:
        start = time.time()
        response = requests.head(url, timeout=timeout, allow_redirects=True)
        return True, response.status_code, round(time.time() - start, 2)
    except Exception as e:
        return False, str(e), 0


# --- Home View ---
def home(request):
    """Renders homepage with user's recent checks."""
    recent_domains = request.session.get("recent_domains", [])
    recent_checks = DomainCheck.objects.filter(domain__in=recent_domains).order_by('-checked_at')[:5]
    return render(request, "index.html", {"recent_checks": recent_checks})


# --- Main API Endpoint ---
def check_adsense(request):
    if request.method != "POST":
        return HttpResponseBadRequest("Invalid method")

    domain_input = request.POST.get("domain", "").strip().lower()
    is_valid, domain = validate_domain(domain_input)

    if not domain or not is_valid:
        return JsonResponse({"error": "Invalid domain or URL format."}, status=400)

    # --- Check cache ---
    record = DomainCheck.objects.filter(domain=domain).first()
    if record and (timezone.now() - record.checked_at).total_seconds() < 86400:
        result_data = {
            "domain": record.domain,
            "status": record.status,
            "confidence": record.confidence,
            "notes": record.notes,
            "cached": True
        }
        return JsonResponse(result_data)

    # --- Perform new check ---
    notes, confidence = [], 50

    # DNS Check
    dns_ok, dns_info = dns_resolve(domain)
    if dns_ok:
        confidence += 20
        notes.append(f"DNS OK ({dns_info})")
    else:
        confidence = 0
        notes.append(f"DNS failed: {dns_info}")
        status = "Unregistered"
        notes_text = " | ".join(notes)

        # Save record as unregistered
        DomainCheck.objects.update_or_create(
            domain=domain,
            defaults={
                "status": status,
                "confidence": confidence,
                "notes": notes_text,
                "checked_at": timezone.now()
            }
        )

        # Save to recent session
        recent = request.session.get("recent_domains", [])
        if domain not in recent:
            recent.insert(0, domain)
        if len(recent) > 5:
            recent = recent[:5]
        request.session["recent_domains"] = recent
        request.session.modified = True

        return JsonResponse({
            "error": "This domain appears to be unregistered or unreachable.",
            "domain": domain
        }, status=400)

    # HTTP HEAD
    http_ok, http_status, _ = http_head(f"https://{domain}")
    if not http_ok:
        http_ok, http_status, _ = http_head(f"http://{domain}")
    if http_ok and isinstance(http_status, int) and 200 <= http_status < 400:
        confidence += 15
        notes.append(f"HTTP status: {http_status}")
    else:
        confidence -= 10
        notes.append(f"HTTP check failed: {http_status}")

    # AdSense script reachability
    ads_url = "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js"
    ads_ok, ads_status, _ = http_head(ads_url)
    if ads_ok and isinstance(ads_status, int) and 200 <= ads_status < 400:
        confidence += 15
        notes.append("AdSense script reachable")
    else:
        confidence -= 5
        notes.append(f"AdSense check: {ads_status}")

    # Determine status
    if confidence >= 60:
        status = "Eligible"
    elif confidence <= 30:
        status = "Banned"
    else:
        status = "Uncertain"

    notes_text = " | ".join(notes)

    # --- Save or update DB record ---
    record, _ = DomainCheck.objects.update_or_create(
        domain=domain,
        defaults={
            "status": status,
            "confidence": confidence,
            "notes": notes_text,
            "checked_at": timezone.now()
        }
    )

    result_data = {
        "domain": record.domain,
        "status": record.status,
        "confidence": record.confidence,
        "notes": record.notes,
        "cached": False
    }

    # --- Save recent checks in session ---
    recent = request.session.get("recent_domains", [])
    if domain not in recent:
        recent.insert(0, domain)
    if len(recent) > 5:
        recent = recent[:5]
    request.session["recent_domains"] = recent
    request.session.modified = True

    return JsonResponse(result_data)


def share_result(request, domain):
    record = DomainCheck.objects.filter(domain=domain).first()
    if not record:
        return render(request, "error.html", {"message": "Result not found."})
    return render(request, "result_share.html", {"record": record})

#About Section
def about(request):
    return render(request,'about.html')


#Send Message

def contact(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        email = request.POST.get("email", "").strip()
        subject = request.POST.get("subject", "").strip()
        message = request.POST.get("message", "").strip()

        if not name or not email or not message:
            messages.error(request, "All fields except subject are required.")
        else:
            ContactMessage.objects.create(
                name=name,
                email=email,
                subject=subject,
                message=message
            )
            messages.success(request, "✅ Your message has been sent successfully! We’ll get back soon.")
            return redirect("user:contact")  # update 'user' if your app name differs

    return render(request, "contact.html")