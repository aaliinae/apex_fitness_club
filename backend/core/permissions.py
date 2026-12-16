from rest_framework.permissions import BasePermission, SAFE_METHODS
class IsStaffRole(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role in ('receptionist','manager','trainer'))
    def has_object_permission(self, request, view, obj):
        if request.user.role in ('receptionist','manager'): return True
        profile=getattr(request.user,'trainer_profile',None)
        return bool(profile and getattr(obj,'trainer_id',getattr(obj,'id',None))==profile.id)
class IsManager(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role=='manager')
class IsClubStaff(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role in ('receptionist','manager'))
