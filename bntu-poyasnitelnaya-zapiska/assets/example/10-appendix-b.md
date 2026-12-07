# ПРИЛОЖЕНИЕ Б

::: file "ClaimService.cs"
```csharp
using System;
using System.Threading.Tasks;

namespace Claims.Server
{
    public sealed class ClaimService
    {
        private readonly IClaimRepository _repository;
        private readonly IHistoryRepository _history;
        private readonly IAccessService _access;

        public ClaimService(
            IClaimRepository repository,
            IHistoryRepository history,
            IAccessService access)
        {
            _repository = repository;
            _history = history;
            _access = access;
        }

        public async Task<Result> ProcessAsync(Claim claim, User user)
        {
            if (!_access.CanEdit(user, claim))
                return Result.Denied("Недостаточно прав");

            claim.Status = ClaimStatus.InProgress;
            claim.AssigneeId = user.Id;

            await _repository.SaveAsync(claim);
            await _history.AddAsync(claim.Id, user.Id, "Взята в работу");

            return Result.Ok(claim);
        }
    }
}
```
