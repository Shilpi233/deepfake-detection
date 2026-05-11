from django.http import HttpResponse


def home(request):
    return HttpResponse(
        """
        <html>
            <head><title>DeepDetect Backend</title></head>
            <body style=\"font-family: Arial, sans-serif; padding: 24px;\">
                <h2>DeepDetect Backend is Running</h2>
                <p>Backend successfully started.</p>
                <ul>
                    <li><a href=\"/api/v1/health/\">Health Check</a></li>
                    <li>POST <code>/api/v1/detect/</code> with form-data key: <code>file</code></li>
                </ul>
            </body>
        </html>
        """
    )
