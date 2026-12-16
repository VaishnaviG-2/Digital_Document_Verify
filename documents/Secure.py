@login_required
def secure_file_view(request, pk):
    document = Document.objects.get(pk=pk)

    if request.user == document.user or request.user.role == 'admin':
        return FileResponse(document.file.open())
    return HttpResponseForbidden()
