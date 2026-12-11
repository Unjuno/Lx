# L1 v62: recover the receipt without resubmitting

Run `bash recovery/restore-v62.sh PRIVATE_SITE_PROJECT_ID EMPTY_DIRECTORY`
from the repository root. This restores v61 and applies only the read-only
receipt change. It does not publish the site or restore private data.
The existing v61 runtime archive requirements still apply.

When a submit response is unavailable, use the original `request_id` with
`runner_request_receipt`. If already known, supply the exact
`expected_fingerprint`. On a match, use the returned `job_id` with
`runner_result`. Receipt lookup never starts a job. A missing receipt is
not permission to retry; a retained receipt with expired result data is not
evidence that the job stopped. Only a matching stop record establishes that.
